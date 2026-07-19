"""
ResearchPipeline — 5-stage async pipeline:
  1. Topic normalization
  2. Web search (DuckDuckGo, no API key needed; swap for Tavily if you have a key)
  3. Source extraction (async scrape + BeautifulSoup)
  4. Brief generation (Groq LLM)
  5. Outline generation (Groq LLM)
"""

import asyncio
import re
import hashlib
import httpx
from bs4 import BeautifulSoup
from typing import AsyncGenerator
from groq import Groq
from cache import SimpleCache

# --------------------------------------------------------------------------- #
#  Prompts
# --------------------------------------------------------------------------- #

EXTRACT_PROMPT = """You are a content research analyst. Given scraped text from web sources about a topic,
extract 6-10 key facts, statistics, quotes, or insights valuable for writing a comprehensive article.

Rules:
- Each fact must be specific and citable
- Prefer data points over vague claims
- Include any notable expert opinions or statistics
- Format as a numbered list

Topic: {topic}

Source content:
{content}
"""

BRIEF_PROMPT = """You are a senior content strategist. Write a concise research brief (250-350 words) for a content writer.

Structure it exactly as:
## Core Thesis
[One sentence thesis]

## Target Audience
[Who this article is for + their pain points]

## Key Content Angles
1. [Angle 1 with explanation]
2. [Angle 2 with explanation]
3. [Angle 3 with explanation]

## Critical Insights
[2-3 insights the reader must walk away with]

## Competitive Gap
[What most articles miss about this topic — the differentiation opportunity]

Topic: {topic}

Key facts from research:
{facts}
"""

OUTLINE_PROMPT = """You are a senior SEO content strategist. Generate a full content outline for a {length}-word article.

Rules:
- Include H1, H2s, and H3s
- Each section needs a 1-sentence description of what to cover
- Each section needs a target word count
- Include an FAQ section with 3-5 questions
- Mark which H2s are high SEO-value sections with [SEO]
- Include suggested internal link placeholders as [LINK: topic]

Topic: {topic}

Research brief:
{brief}

Return the outline in clean markdown format.
"""

# --------------------------------------------------------------------------- #
#  Word count targets
# --------------------------------------------------------------------------- #

LENGTH_MAP = {
    "short": "800",
    "medium": "1500",
    "long": "2500",
}

# --------------------------------------------------------------------------- #
#  DuckDuckGo search (no API key needed)
# --------------------------------------------------------------------------- #

async def ddg_search(query: str, num_results: int = 5) -> list[dict]:
    """
    Lightweight DuckDuckGo HTML scrape.
    For production, replace with Tavily: pip install tavily-python
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)",
    }
    results = []
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query, "kl": "us-en"},
                headers=headers,
            )
            soup = BeautifulSoup(resp.text, "html.parser")
            for r in soup.select(".result__body")[:num_results]:
                title_el = r.select_one(".result__title")
                url_el = r.select_one(".result__url")
                snippet_el = r.select_one(".result__snippet")
                if title_el and url_el:
                    url = url_el.get_text(strip=True)
                    if not url.startswith("http"):
                        url = "https://" + url
                    results.append({
                        "title": title_el.get_text(strip=True),
                        "url": url,
                        "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                    })
    except Exception as e:
        # Fallback: return placeholder if search fails
        results = [
            {"title": f"Search result {i+1} for: {query}", "url": f"https://example.com/{i}", "snippet": ""}
            for i in range(num_results)
        ]
    return results


# --------------------------------------------------------------------------- #
#  Async page scraper
# --------------------------------------------------------------------------- #

async def scrape_page(url: str, client: httpx.AsyncClient) -> str:
    """Scrape and clean a single URL. Returns up to 1500 chars of clean text."""
    try:
        resp = await client.get(url, timeout=10, follow_redirects=True)
        soup = BeautifulSoup(resp.text, "html.parser")
        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()
        # Prefer article/main, fallback to body
        main = soup.find("article") or soup.find("main") or soup.find("body")
        text = main.get_text(separator=" ", strip=True) if main else ""
        # Clean whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text[:2000]  # Cap at 2000 chars per source
    except Exception:
        return ""


async def scrape_all(sources: list[dict]) -> str:
    """Async-scrape all sources concurrently, combine into one string."""
    async with httpx.AsyncClient(
        headers={"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"},
        timeout=12,
        follow_redirects=True,
    ) as client:
        tasks = [scrape_page(s["url"], client) for s in sources]
        pages = await asyncio.gather(*tasks, return_exceptions=True)

    chunks = []
    for source, page in zip(sources, pages):
        if isinstance(page, str) and page.strip():
            chunks.append(f"--- Source: {source['title']} ---\n{page}\n")
        elif source.get("snippet"):
            chunks.append(f"--- Source: {source['title']} ---\n{source['snippet']}\n")

    return "\n".join(chunks) if chunks else "No content extracted."


# --------------------------------------------------------------------------- #
#  Groq LLM call
# --------------------------------------------------------------------------- #

def llm_call(client: Groq, prompt: str, max_tokens: int = 1024) -> str:
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()


# --------------------------------------------------------------------------- #
#  Pipeline
# --------------------------------------------------------------------------- #

class ResearchPipeline:
    def __init__(self, groq_client: Groq):
        self.groq = groq_client
        self.cache = SimpleCache()

    async def run(
        self, topic: str, num_sources: int = 5, article_length: str = "medium"
    ) -> AsyncGenerator[dict, None]:

        # ------------------------------------------------------------------ #
        #  Stage 1 — Topic normalization
        # ------------------------------------------------------------------ #
        yield {"stage": 1, "status": "active", "data": {}}
        await asyncio.sleep(0.1)
        clean_topic = topic.strip()
        search_query = re.sub(r"[^\w\s\-]", "", clean_topic)
        yield {
            "stage": 1,
            "status": "done",
            "data": {"topic": clean_topic, "search_query": search_query},
        }

        # ------------------------------------------------------------------ #
        #  Stage 2 — Web search
        # ------------------------------------------------------------------ #
        yield {"stage": 2, "status": "active", "data": {}}
        try:
            cache_key = hashlib.md5(f"search:{search_query}:{num_sources}".encode()).hexdigest()
            sources = self.cache.get(cache_key)
            if not sources:
                sources = await ddg_search(search_query, num_sources)
                self.cache.set(cache_key, sources, ttl=3600)

            yield {
                "stage": 2,
                "status": "done",
                "data": {"sources": sources, "count": len(sources)},
            }
        except Exception as e:
            yield {"stage": 2, "status": "error", "data": {"error": str(e)}}
            return

        # ------------------------------------------------------------------ #
        #  Stage 3 — Extract sources
        # ------------------------------------------------------------------ #
        yield {"stage": 3, "status": "active", "data": {}}
        try:
            scraped = await scrape_all(sources)
            prompt = EXTRACT_PROMPT.format(topic=clean_topic, content=scraped[:6000])
            facts = await asyncio.to_thread(llm_call, self.groq, prompt, 800)
            yield {
                "stage": 3,
                "status": "done",
                "data": {"facts": facts, "chars_scraped": len(scraped)},
            }
        except Exception as e:
            yield {"stage": 3, "status": "error", "data": {"error": str(e)}}
            return

        # ------------------------------------------------------------------ #
        #  Stage 4 — Generate brief
        # ------------------------------------------------------------------ #
        yield {"stage": 4, "status": "active", "data": {}}
        try:
            prompt = BRIEF_PROMPT.format(topic=clean_topic, facts=facts)
            brief = await asyncio.to_thread(llm_call, self.groq, prompt, 700)
            yield {"stage": 4, "status": "done", "data": {"brief": brief}}
        except Exception as e:
            yield {"stage": 4, "status": "error", "data": {"error": str(e)}}
            return

        # ------------------------------------------------------------------ #
        #  Stage 5 — Generate outline
        # ------------------------------------------------------------------ #
        yield {"stage": 5, "status": "active", "data": {}}
        try:
            word_count = LENGTH_MAP.get(article_length, "1500")
            prompt = OUTLINE_PROMPT.format(
                topic=clean_topic, brief=brief, length=word_count
            )
            outline = await asyncio.to_thread(llm_call, self.groq, prompt, 1024)
            yield {"stage": 5, "status": "done", "data": {"outline": outline}}
        except Exception as e:
            yield {"stage": 5, "status": "error", "data": {"error": str(e)}}
