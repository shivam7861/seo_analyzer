# AI Content Research Agent

A production-grade, 5-stage agentic pipeline that takes a **topic** and produces a **research brief + content outline** — fully automated.

```
Topic → Search Web → Extract Sources → Generate Brief → Generate Outline
```

---

## Architecture

```
frontend/           (Streamlit UI — SSE streaming)
  app.py

backend/            (FastAPI — async pipeline)
  main.py           ← API routes
  pipeline.py       ← 5-stage ResearchPipeline
  cache.py          ← In-memory TTL cache
```

---

## Quick Start

### 1. Clone & set up environment

```bash
git clone <this-repo>
cd ai-research-agent
```

### 2. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

# Set your API keys
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# Start the backend
uvicorn main:app --reload --port 8000
```

### 3. Frontend setup (new terminal)

```bash
cd frontend
pip install -r requirements.txt

streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## API Keys

| Key | Where to get | Required |
|-----|-------------|----------|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) — free | ✅ Yes |
| `TAVILY_API_KEY` | [app.tavily.com](https://app.tavily.com) — free tier | Optional |

> Without Tavily, the agent uses DuckDuckGo (no key needed). Tavily gives more reliable, structured results.

---

## Upgrading to Tavily (recommended)

In `pipeline.py`, replace the `ddg_search` function with:

```python
from tavily import TavilyClient
import os

async def ddg_search(query: str, num_results: int = 5) -> list[dict]:
    client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    results = client.search(query, max_results=num_results)
    return [
        {"title": r["title"], "url": r["url"], "snippet": r["content"]}
        for r in results["results"]
    ]
```

Install: `pip install tavily-python`

---

## Upgrading to Redis cache (production)

In `cache.py`, replace `SimpleCache` with:

```python
import redis, json, os

class SimpleCache:
    def __init__(self):
        self.r = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"))

    def get(self, key):
        val = self.r.get(key)
        return json.loads(val) if val else None

    def set(self, key, value, ttl=3600):
        self.r.setex(key, ttl, json.dumps(value))
```

---

## API Endpoints

### `POST /research/stream`
Server-Sent Events stream. Each event:
```json
{"stage": 1, "status": "active"|"done"|"error", "data": {...}}
```

### `POST /research`
Synchronous — returns full result dict.

**Request body:**
```json
{
  "topic": "Generative Engine Optimization for SaaS",
  "num_sources": 5,
  "article_length": "medium"
}
```

---

## Extending the pipeline

Add a Stage 6 (e.g. keyword research) by appending to `pipeline.py`:

```python
# Stage 6 — Keyword suggestions
yield {"stage": 6, "status": "active", "data": {}}
keywords_prompt = f"Given this outline, suggest 15 SEO keywords with intent labels (informational/commercial/transactional):\n{outline}"
keywords = await asyncio.to_thread(llm_call, self.groq, keywords_prompt, 500)
yield {"stage": 6, "status": "done", "data": {"keywords": keywords}}
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | Groq (llama-3.3-70b-versatile) |
| Web search | DuckDuckGo / Tavily |
| Scraping | httpx + BeautifulSoup4 |
| Backend | FastAPI + uvicorn |
| Streaming | Server-Sent Events (SSE) |
| Frontend | Streamlit |
| Cache | In-memory (SimpleCache) / Redis |
