# 🔍 AI SEO + GEO Analyzer

> Open-source SEO & Generative Engine Optimization analyzer built with  
> **FastAPI · Streamlit · Groq (Llama 3.3 70B) · BeautifulSoup**

---

## What it does

| Input | Output |
|---|---|
| Any website URL | **SEO Score** (0–100) |
| | **GEO Score** — LLM/AI search visibility |
| | **Missing Headings** with suggested fixes |
| | **Missing FAQs** your site should answer |
| | **LLM Visibility Suggestions** (HIGH/MED/LOW) |
| | **Crawl metadata** — word count, schema, alt tags, links |

**GEO (Generative Engine Optimization)** = how likely your page is to be cited by ChatGPT, Claude, Perplexity etc.

---

## Project Structure

```
seo_analyzer/
├── backend/
│   └── main.py          # FastAPI app — crawler + Groq analysis
├── frontend/
│   └── app.py           # Streamlit dashboard
├── requirements.txt
├── .env                 # Your GROQ_API_KEY goes here
├── start.sh             # One-command startup
└── README.md
```

---

## Setup

### 1. Clone / download the project

```bash
cd seo_analyzer
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get your free Groq API key

1. Go to [https://console.groq.com](https://console.groq.com)
2. Sign up (free)
3. Create an API key

### 5. Set your API key

Edit `.env`:
```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxx
```

---

## Run

### Option A — One command (recommended)

```bash
chmod +x start.sh
./start.sh
```

### Option B — Run separately

**Terminal 1 — Backend:**
```bash
source .env && export GROQ_API_KEY
uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
streamlit run frontend/app.py
```

Then open → **http://localhost:8501**

---

## API

FastAPI auto-generates docs at **http://localhost:8000/docs**

### POST `/analyze`

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

**Response:**
```json
{
  "seo_score": 74,
  "seo_tag": "Good foundation, needs meta improvements",
  "geo_score": 52,
  "geo_tag": "Low LLM visibility — missing schema and FAQs",
  "missing_headings": [...],
  "missing_faqs": [...],
  "llm_suggestions": [...],
  "crawl_meta": {
    "word_count": 843,
    "has_schema": false,
    "missing_alt_images": 3,
    ...
  }
}
```

---

## How scoring works

### SEO Score (rule-based)
| Signal | Deduction |
|---|---|
| Missing title | -15 |
| Title too short/long (<30 or >65 chars) | -7 |
| Missing meta description | -10 |
| No H1 tag | -15 |
| Multiple H1 tags | -5 |
| No H2 tags | -8 |
| Images missing alt text | up to -10 |
| No canonical tag | -5 |
| Word count < 300 | -10 |
| < 3 internal links | -5 |

### GEO Score (rule-based)
| Signal | Deduction |
|---|---|
| No schema markup | -20 |
| No FAQ section | -15 |
| Word count < 500 | -15 |
| No meta description | -10 |
| < 2 external links | -10 |
| No H2 tags | -10 |

LLM (Groq) then generates qualitative analysis, tags, and suggestions on top of these scores.

---

## Stack

| Layer | Tool | Why |
|---|---|---|
| LLM | Groq — Llama 3.3 70B | Free tier, ~300 tokens/sec |
| Backend | FastAPI | Async, auto docs |
| Frontend | Streamlit | Fast Python UI |
| Crawler | requests + BeautifulSoup | Lightweight, real HTML |
| Schema | pydantic | Request validation |

---

## Extending

- **Add Playwright** for JS-rendered SPAs: replace `requests.get` in `crawl_url()`
- **Add PageSpeed API** for Core Web Vitals: call Google's API and merge into scoring
- **Add competitor comparison**: accept multiple URLs, compare scores side by side
- **Add PDF export**: use `reportlab` or `weasyprint` to generate reports
- **Add history/DB**: store results in SQLite with `aiosqlite`
