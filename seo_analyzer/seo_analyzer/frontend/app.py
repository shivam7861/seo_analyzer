import streamlit as st
import requests
import json

# ─── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI SEO + GEO Analyzer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Styling ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Mono&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

.main { background: #0a0a0f; }

h1, h2, h3 { font-family: 'Syne', sans-serif !important; }

/* Hero */
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: 2.4rem;
    font-weight: 800;
    color: #f0eeff;
    letter-spacing: -1px;
    line-height: 1.1;
    margin-bottom: 6px;
}
.hero-title em { color: #7c6dfa; font-style: normal; }
.hero-sub { color: #7a7a9a; font-size: 0.9rem; font-weight: 300; margin-bottom: 28px; }

/* Score card */
.score-card {
    background: #111118;
    border: 1.5px solid #2a2a38;
    border-radius: 16px;
    padding: 24px;
    text-align: center;
}
.score-label {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    letter-spacing: 1px;
    color: #7a7a9a;
    text-transform: uppercase;
    margin-bottom: 8px;
}
.score-num-seo { font-family: 'Syne', sans-serif; font-size: 56px; font-weight: 800; color: #7c6dfa; line-height: 1; }
.score-num-geo { font-family: 'Syne', sans-serif; font-size: 56px; font-weight: 800; color: #3ecfb2; line-height: 1; }
.score-tag { font-size: 12px; color: #7a7a9a; margin-top: 8px; }

/* Panel */
.panel {
    background: #111118;
    border: 1.5px solid #2a2a38;
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 16px;
}
.panel-title {
    font-family: 'Syne', sans-serif;
    font-size: 15px;
    font-weight: 700;
    color: #f0eeff;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.count-badge {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    background: #2a2a38;
    color: #7a7a9a;
    padding: 2px 8px;
    border-radius: 20px;
    margin-left: auto;
}

/* Heading item */
.h-item {
    border-bottom: 1px solid #2a2a38;
    padding: 10px 0;
}
.h-item:last-child { border-bottom: none; }
.h-tag {
    font-family: 'DM Mono', monospace;
    font-size: 10px;
    background: #1a1a24;
    border: 1px solid #2a2a38;
    color: #f5a623;
    padding: 2px 8px;
    border-radius: 6px;
    display: inline-block;
    margin-bottom: 4px;
}
.h-issue { font-size: 13px; color: #7a7a9a; }
.h-fix { font-size: 12px; color: #7c6dfa; font-style: italic; margin-top: 2px; }

/* FAQ item */
.faq-item { border-bottom: 1px solid #2a2a38; padding: 10px 0; }
.faq-item:last-child { border-bottom: none; }
.faq-q { font-size: 13px; font-weight: 500; color: #f0eeff; }
.faq-q::before { content: 'Q: '; color: #e05c8a; font-family: 'DM Mono', monospace; font-size: 11px; }
.faq-why { font-size: 12px; color: #7a7a9a; margin-top: 3px; }

/* LLM suggestion */
.llm-item {
    background: #1a1a24;
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 10px;
    border-left: 3px solid #3ecfb2;
}
.llm-item:last-child { margin-bottom: 0; }
.llm-title { font-size: 13px; font-weight: 600; color: #f0eeff; margin-bottom: 5px; }
.llm-desc { font-size: 12px; color: #7a7a9a; line-height: 1.6; }
.p-high { background: rgba(224,92,92,.15); color: #e05c5c; border: 1px solid rgba(224,92,92,.3); }
.p-medium { background: rgba(245,166,35,.12); color: #f5a623; border: 1px solid rgba(245,166,35,.25); }
.p-low { background: rgba(62,207,178,.1); color: #3ecfb2; border: 1px solid rgba(62,207,178,.2); }
.priority-badge {
    display: inline-block;
    font-family: 'DM Mono', monospace;
    font-size: 9px;
    letter-spacing: .5px;
    padding: 2px 8px;
    border-radius: 20px;
    margin-bottom: 6px;
}

/* Crawl meta */
.meta-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.meta-item {
    background: #1a1a24;
    border-radius: 10px;
    padding: 12px;
    text-align: center;
}
.meta-val { font-family: 'Syne', sans-serif; font-size: 22px; font-weight: 700; color: #7c6dfa; }
.meta-label { font-size: 11px; color: #7a7a9a; margin-top: 2px; }

/* stButton */
div.stButton > button {
    background: #7c6dfa !important;
    color: #fff !important;
    border: none !important;
    border-radius: 12px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 15px !important;
    padding: 12px 32px !important;
    width: 100% !important;
    transition: opacity .2s !important;
}
div.stButton > button:hover { opacity: .85 !important; }
</style>
""", unsafe_allow_html=True)

BACKEND_URL = "http://localhost:8000"

# ─── Hero ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-title">Analyze your site for<br><em>Search & LLM visibility</em></div>
<div class="hero-sub">Real crawl · Groq (Llama 3.3 70B) · SEO + GEO scoring</div>
""", unsafe_allow_html=True)

# ─── Input ────────────────────────────────────────────────────────────────────
col_url, col_btn = st.columns([5, 1])
with col_url:
    url = st.text_input("", placeholder="https://yourwebsite.com", label_visibility="collapsed")
with col_btn:
    st.markdown("<div style='padding-top:4px'></div>", unsafe_allow_html=True)
    analyze = st.button("Analyze →")

# ─── Run ──────────────────────────────────────────────────────────────────────
if analyze and url:
    with st.spinner("Crawling page and running AI analysis…"):
        try:
            resp = requests.post(f"{BACKEND_URL}/analyze", json={"url": url}, timeout=60)
            if resp.status_code != 200:
                st.error(f"Backend error: {resp.text}")
                st.stop()
            data = resp.json()
        except requests.exceptions.ConnectionError:
            st.error("Cannot reach backend. Make sure FastAPI is running: `uvicorn backend.main:app --reload`")
            st.stop()
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

    # ── Scores ──────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"""
        <div class="score-card">
            <div class="score-label">SEO Score</div>
            <div class="score-num-seo">{data.get('seo_score', '—')}</div>
            <div class="score-tag">{data.get('seo_tag', '')}</div>
        </div>""", unsafe_allow_html=True)
        st.progress(int(data.get("seo_score", 0)) / 100)
    with c2:
        st.markdown(f"""
        <div class="score-card">
            <div class="score-label">GEO Score</div>
            <div class="score-num-geo">{data.get('geo_score', '—')}</div>
            <div class="score-tag">{data.get('geo_tag', '')}</div>
        </div>""", unsafe_allow_html=True)
        st.progress(int(data.get("geo_score", 0)) / 100)

    # ── Crawl metadata ──────────────────────────────────────────────────────
    meta = data.get("crawl_meta", {})
    if meta:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<div class="panel"><div class="panel-title">📊 Page Crawl Summary</div>', unsafe_allow_html=True)
        m1, m2, m3, m4, m5, m6 = st.columns(6)
        m1.metric("Word Count", meta.get("word_count", 0))
        m2.metric("Total Images", meta.get("total_images", 0))
        m3.metric("Missing Alt", meta.get("missing_alt_images", 0))
        m4.metric("Internal Links", meta.get("internal_links", 0))
        m5.metric("Schema", "✅" if meta.get("has_schema") else "❌")
        m6.metric("Canonical", "✅" if meta.get("has_canonical") else "❌")
        if meta.get("schema_types"):
            st.caption(f"Schema types found: {', '.join(meta['schema_types'])}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Three columns: Headings | FAQs | LLM Suggestions ───────────────────
    col_h, col_f, col_l = st.columns(3)

    # Headings
    with col_h:
        headings = data.get("missing_headings", [])
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">⚠️ Missing Headings
                <span class="count-badge">{len(headings)}</span>
            </div>""", unsafe_allow_html=True)
        for h in headings:
            st.markdown(f"""
            <div class="h-item">
                <span class="h-tag">{h.get('tag','')}</span>
                <div class="h-issue">{h.get('issue','')}</div>
                <div class="h-fix">→ "{h.get('suggestion','')}"</div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # FAQs
    with col_f:
        faqs = data.get("missing_faqs", [])
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">❓ Missing FAQs
                <span class="count-badge">{len(faqs)}</span>
            </div>""", unsafe_allow_html=True)
        for f in faqs:
            st.markdown(f"""
            <div class="faq-item">
                <div class="faq-q">{f.get('question','')}</div>
                <div class="faq-why">{f.get('reason','')}</div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # LLM Suggestions
    with col_l:
        suggestions = data.get("llm_suggestions", [])
        st.markdown(f"""
        <div class="panel">
            <div class="panel-title">🤖 LLM Visibility
                <span class="count-badge">{len(suggestions)}</span>
            </div>""", unsafe_allow_html=True)
        for s in suggestions:
            p = s.get("priority", "low")
            pcls = f"p-{p}"
            st.markdown(f"""
            <div class="llm-item">
                <span class="priority-badge {pcls}">{p.upper()}</span>
                <div class="llm-title">{s.get('title','')}</div>
                <div class="llm-desc">{s.get('description','')}</div>
            </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    # ── JSON export ─────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("📥 Export raw JSON"):
        st.json(data)
        st.download_button(
            "Download JSON",
            data=json.dumps(data, indent=2),
            file_name="seo_geo_report.json",
            mime="application/json"
        )

elif analyze and not url:
    st.warning("Please enter a URL to analyze.")
