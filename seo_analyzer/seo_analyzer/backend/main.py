import os
import re
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
import logging

# Set up logging format and logger instance
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] (%(name)s) %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("seo_analyzer")

# Load .env file automatically
load_dotenv()

app = FastAPI(title="AI SEO + GEO Analyzer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL = "llama-3.3-70b-versatile"


class AnalyzeRequest(BaseModel):
    url: str


# ─── Crawler ────────────────────────────────────────────────────────────────

def crawl_url(url: str) -> dict:
    logger.info(f"Crawling URL initiated: {url}")
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
        )
    }
    try:
        start_time = time.time()
        resp = requests.get(url, headers=headers, timeout=12)
        resp.raise_for_status()
        logger.info(f"Crawl fetch completed in {time.time() - start_time:.2f}s with status {resp.status_code}")
    except Exception as e:
        logger.error(f"Crawl fetch failed for {url}: {e}")
        raise HTTPException(status_code=400, detail=f"Could not fetch URL: {e}")

    soup = BeautifulSoup(resp.text, "html.parser")

    # Title
    title = soup.title.string.strip() if soup.title else ""

    # Meta description
    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": "meta_description"}) or \
               soup.find("meta", attrs={"name": "description"})
    if meta_tag:
        meta_desc = meta_tag.get("content", "")

    # Headings
    headings = {}
    for tag in ["h1", "h2", "h3", "h4"]:
        headings[tag.upper()] = [h.get_text(strip=True) for h in soup.find_all(tag)]

    # All paragraph text (first 3000 chars for context)
    paragraphs = [p.get_text(strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 40]
    body_text = " ".join(paragraphs)[:3000]

    # Images without alt
    images = soup.find_all("img")
    missing_alt = sum(1 for img in images if not img.get("alt"))

    # Links
    all_links = soup.find_all("a", href=True)
    internal_links, external_links = 0, 0
    base_domain = urlparse(url).netloc
    for link in all_links:
        href = link["href"]
        full = urljoin(url, href)
        if urlparse(full).netloc == base_domain:
            internal_links += 1
        else:
            external_links += 1

    # Schema markup
    schema_tags = soup.find_all("script", attrs={"type": "application/ld+json"})
    has_schema = len(schema_tags) > 0
    schema_types = []
    for s in schema_tags:
        try:
            data = json.loads(s.string or "")
            t = data.get("@type", "")
            if t:
                schema_types.append(t)
        except Exception:
            pass

    # Canonical
    canonical = soup.find("link", attrs={"rel": "canonical"})
    has_canonical = canonical is not None

    # Robots meta
    robots_meta = soup.find("meta", attrs={"name": "robots"})
    robots_content = robots_meta.get("content", "") if robots_meta else ""

    # Word count
    word_count = len(re.findall(r"\w+", soup.get_text()))

    # FAQ sections already present
    faq_section = bool(soup.find(id=re.compile(r"faq", re.I)) or
                       soup.find(class_=re.compile(r"faq", re.I)))

    logger.info(
        f"Crawl parsing complete: Title='{title[:40]}...', "
        f"Word Count={word_count}, Total Images={len(images)}, "
        f"Missing Alt={missing_alt}, Internal Links={internal_links}"
    )

    return {
        "url": url,
        "title": title,
        "meta_description": meta_desc,
        "headings": headings,
        "body_text_snippet": body_text,
        "word_count": word_count,
        "total_images": len(images),
        "missing_alt_images": missing_alt,
        "internal_links": internal_links,
        "external_links": external_links,
        "has_schema": has_schema,
        "schema_types": schema_types,
        "has_canonical": has_canonical,
        "robots_content": robots_content,
        "has_faq_section": faq_section,
    }


# ─── Rule-based quick scores ────────────────────────────────────────────────

def compute_quick_scores(crawl: dict) -> tuple[int, int]:
    logger.info("Computing quick rule-based SEO/GEO scores...")
    seo = 100
    geo = 100

    # SEO deductions
    if not crawl["title"]:
        seo -= 15
    elif len(crawl["title"]) < 30 or len(crawl["title"]) > 65:
        seo -= 7

    if not crawl["meta_description"]:
        seo -= 10
    elif len(crawl["meta_description"]) < 80 or len(crawl["meta_description"]) > 165:
        seo -= 5

    if not crawl["headings"].get("H1"):
        seo -= 15
    elif len(crawl["headings"]["H1"]) > 1:
        seo -= 5

    if not crawl["headings"].get("H2"):
        seo -= 8

    if crawl["missing_alt_images"] > 0:
        deduction = min(10, crawl["missing_alt_images"] * 2)
        seo -= deduction

    if not crawl["has_canonical"]:
        seo -= 5

    if crawl["word_count"] < 300:
        seo -= 10
    elif crawl["word_count"] < 600:
        seo -= 5

    if crawl["internal_links"] < 3:
        seo -= 5

    # GEO deductions
    if not crawl["has_schema"]:
        geo -= 20
    if not crawl["has_faq_section"]:
        geo -= 15
    if crawl["word_count"] < 500:
        geo -= 15
    if not crawl["meta_description"]:
        geo -= 10
    if crawl["external_links"] < 2:
        geo -= 10
    if not crawl["headings"].get("H2"):
        geo -= 10

    seo = max(0, min(100, seo))
    geo = max(0, min(100, geo))
    logger.info(f"Computed quick scores -> SEO: {seo}/100, GEO: {geo}/100")
    return seo, geo


# ─── Groq LLM analysis ──────────────────────────────────────────────────────

def analyze_with_groq(crawl: dict, seo_score: int, geo_score: int) -> dict:
    logger.info(f"Requesting LLM optimization suggestions from Groq (model={MODEL})...")
    client = Groq(api_key=GROQ_API_KEY)

    prompt = f"""You are a senior SEO and GEO (Generative Engine Optimization) expert.

Here is the crawled data for: {crawl['url']}

CRAWL DATA:
- Page Title: "{crawl['title']}"
- Meta Description: "{crawl['meta_description']}"
- H1 tags: {crawl['headings'].get('H1', [])}
- H2 tags: {crawl['headings'].get('H2', [])}
- H3 tags: {crawl['headings'].get('H3', [])}
- Word count: {crawl['word_count']}
- Images missing alt text: {crawl['missing_alt_images']} of {crawl['total_images']}
- Has schema markup: {crawl['has_schema']} (types: {crawl['schema_types']})
- Has canonical tag: {crawl['has_canonical']}
- Has FAQ section: {crawl['has_faq_section']}
- Internal links: {crawl['internal_links']}
- External links: {crawl['external_links']}
- Body text snippet: "{crawl['body_text_snippet'][:800]}"

Pre-computed scores: SEO={seo_score}/100, GEO={geo_score}/100

Based on this real crawl data, return ONLY a valid JSON object with this exact structure:
{{
  "seo_score": {seo_score},
  "seo_tag": "<one-line verdict, e.g. 'Needs improvement in meta and structure'>",
  "geo_score": {geo_score},
  "geo_tag": "<one-line verdict on LLM/AI search visibility>",
  "missing_headings": [
    {{
      "tag": "H1|H2|H3",
      "issue": "<specific issue found from the crawl>",
      "suggestion": "<exact heading text to add>"
    }}
  ],
  "missing_faqs": [
    {{
      "question": "<specific FAQ question this site should answer>",
      "reason": "<why this helps SEO and LLM visibility>"
    }}
  ],
  "llm_suggestions": [
    {{
      "title": "<short action title>",
      "description": "<2-3 sentence actionable suggestion for LLM/AI search visibility>",
      "priority": "high|medium|low"
    }}
  ]
}}

Rules:
- missing_headings: 3-6 items, based on actual heading gaps found
- missing_faqs: 4-7 specific questions relevant to this site's industry
- llm_suggestions: 4-6 items covering structured data, entity clarity, answer-optimized content, E-E-A-T signals, citation-worthiness
- Be specific to this actual domain and its industry — not generic advice
- Return ONLY the JSON. No markdown, no explanation, no extra text.
"""

    start_time = time.time()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=2000,
    )
    logger.info(f"Groq LLM response received in {time.time() - start_time:.2f}s")

    raw = response.choices[0].message.content
    clean = raw.replace("```json", "").replace("```", "").strip()

    # Extract JSON if surrounded by text
    match = re.search(r"\{.*\}", clean, re.DOTALL)
    if match:
        clean = match.group(0)

    try:
        parsed_result = json.loads(clean)
        logger.info("Successfully parsed JSON response from Groq client")
        return parsed_result
    except Exception as e:
        logger.error(f"Failed to parse Groq response as JSON. Error: {e}. Raw content: {raw}")
        raise HTTPException(status_code=500, detail=f"LLM did not return valid JSON: {e}")


# ─── Main endpoint ───────────────────────────────────────────────────────────

@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    logger.info(f"=== Incoming POST request to /analyze for URL: {req.url} ===")
    if not GROQ_API_KEY:
        logger.error("GROQ_API_KEY not configured in environment.")
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set in environment.")

    url = req.url.strip()
    if not url.startswith("http"):
        url = "https://" + url

    # 1. Crawl
    logger.info("Step 1/4: Launching crawler...")
    crawl_data = crawl_url(url)

    # 2. Quick rule-based scores
    logger.info("Step 2/4: Scoring page structure...")
    seo_score, geo_score = compute_quick_scores(crawl_data)

    # 3. LLM analysis via Groq
    logger.info("Step 3/4: Executing Groq LLM SEO/GEO analysis...")
    llm_result = analyze_with_groq(crawl_data, seo_score, geo_score)

    # 4. Merge crawl metadata into response
    logger.info("Step 4/4: Building and returning final response schema...")
    llm_result["crawl_meta"] = {
        "title": crawl_data["title"],
        "word_count": crawl_data["word_count"],
        "total_images": crawl_data["total_images"],
        "missing_alt_images": crawl_data["missing_alt_images"],
        "has_schema": crawl_data["has_schema"],
        "schema_types": crawl_data["schema_types"],
        "has_canonical": crawl_data["has_canonical"],
        "has_faq_section": crawl_data["has_faq_section"],
        "internal_links": crawl_data["internal_links"],
        "external_links": crawl_data["external_links"],
    }

    logger.info(f"=== /analyze completed successfully for URL: {url} ===")
    return llm_result


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL}
