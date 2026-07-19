"""
AI Content Research Agent — Streamlit Frontend
Run: streamlit run app.py
"""

import streamlit as st
import requests
import json
import time

# ------------------------------------------------------------------ #
#  Config
# ------------------------------------------------------------------ #

BACKEND_URL = "http://localhost:8000"

STAGE_CONFIG = [
    {
        "num": 1,
        "icon": "💡",
        "title": "Topic Input",
        "desc": "Normalizing and preparing your topic",
    },
    {
        "num": 2,
        "icon": "🔍",
        "title": "Search Web",
        "desc": "Finding authoritative sources across the web",
    },
    {
        "num": 3,
        "icon": "📄",
        "title": "Extract Sources",
        "desc": "Scraping and extracting key facts from each source",
    },
    {
        "num": 4,
        "icon": "📋",
        "title": "Generate Brief",
        "desc": "Synthesizing research into a structured content brief",
    },
    {
        "num": 5,
        "icon": "🗂️",
        "title": "Generate Outline",
        "desc": "Building your full H1/H2/H3 content outline",
    },
]

# ------------------------------------------------------------------ #
#  Page setup
# ------------------------------------------------------------------ #

st.set_page_config(
    page_title="AI Content Research Agent",
    page_icon="🔬",
    layout="wide",
)

st.markdown("""
<style>
    .stage-card {
        padding: 12px 16px;
        border-radius: 8px;
        margin-bottom: 8px;
        border: 1px solid #e5e7eb;
        background: #f9fafb;
    }
    .stage-active {
        border-color: #3b82f6;
        background: #eff6ff;
    }
    .stage-done {
        border-color: #22c55e;
        background: #f0fdf4;
    }
    .stage-error {
        border-color: #ef4444;
        background: #fef2f2;
    }
    .result-section {
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 16px;
        background: white;
    }
    .source-chip {
        display: inline-block;
        background: #e0f2fe;
        color: #0369a1;
        border-radius: 6px;
        padding: 3px 10px;
        font-size: 13px;
        margin: 3px;
    }
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ #
#  Header
# ------------------------------------------------------------------ #

st.title("🔬 AI Content Research Agent")
st.caption("Topic → Search → Extract → Brief → Outline — fully automated")

# ------------------------------------------------------------------ #
#  Sidebar controls
# ------------------------------------------------------------------ #

with st.sidebar:
    st.header("⚙️ Settings")
    num_sources = st.slider("Number of sources", 3, 10, 5)
    article_length = st.selectbox(
        "Target article length",
        options=["short", "medium", "long"],
        index=1,
        format_func=lambda x: {"short": "Short (~800 words)", "medium": "Medium (~1500 words)", "long": "Long (~2500 words)"}[x],
    )
    st.divider()
    st.markdown("**Backend**: `localhost:8000`")
    try:
        r = requests.get(f"{BACKEND_URL}/health", timeout=2)
        if r.ok:
            st.success("✅ Connected")
        else:
            st.error("❌ Backend error")
    except Exception:
        st.error("❌ Backend not reachable\n\nStart it with:\n```\nuvicorn main:app --reload\n```")

# ------------------------------------------------------------------ #
#  Main input
# ------------------------------------------------------------------ #

col1, col2 = st.columns([4, 1])
with col1:
    topic = st.text_input(
        "Research topic",
        placeholder="e.g. Generative Engine Optimization for B2B SaaS brands",
        label_visibility="collapsed",
    )
with col2:
    run = st.button("🚀 Run Agent", type="primary", use_container_width=True)

# ------------------------------------------------------------------ #
#  Pipeline stages display
# ------------------------------------------------------------------ #

st.subheader("Pipeline")

stage_placeholders = {}
cols = st.columns(5)
for i, stage in enumerate(STAGE_CONFIG):
    with cols[i]:
        stage_placeholders[stage["num"]] = st.empty()
        stage_placeholders[stage["num"]].markdown(
            f"""<div class='stage-card'>
                <div style='font-size:22px'>{stage['icon']}</div>
                <div style='font-weight:600;font-size:13px;margin-top:4px'>{stage['title']}</div>
                <div style='font-size:11px;color:#6b7280;margin-top:2px'>{stage['desc']}</div>
            </div>""",
            unsafe_allow_html=True,
        )

# ------------------------------------------------------------------ #
#  Results placeholders
# ------------------------------------------------------------------ #

st.divider()
results_area = st.empty()

# ------------------------------------------------------------------ #
#  Run pipeline
# ------------------------------------------------------------------ #

def update_stage(num: int, status: str, detail: str = ""):
    stage = STAGE_CONFIG[num - 1]
    css_class = {"active": "stage-active", "done": "stage-done", "error": "stage-error"}.get(status, "stage-card")
    status_icon = {"active": "⏳", "done": "✅", "error": "❌"}.get(status, "")
    stage_placeholders[num].markdown(
        f"""<div class='stage-card {css_class}'>
            <div style='font-size:22px'>{stage['icon']} {status_icon}</div>
            <div style='font-weight:600;font-size:13px;margin-top:4px'>{stage['title']}</div>
            <div style='font-size:11px;color:#6b7280;margin-top:2px'>{detail or stage['desc']}</div>
        </div>""",
        unsafe_allow_html=True,
    )


if run and topic.strip():
    result_data = {}

    with requests.Session() as session:
        try:
            with session.post(
                f"{BACKEND_URL}/research/stream",
                json={"topic": topic, "num_sources": num_sources, "article_length": article_length},
                stream=True,
                timeout=120,
            ) as resp:
                if not resp.ok:
                    st.error(f"Backend error: {resp.status_code}")
                    st.stop()

                for line in resp.iter_lines():
                    if not line:
                        continue
                    raw = line.decode("utf-8") if isinstance(line, bytes) else line
                    if not raw.startswith("data:"):
                        continue
                    payload = raw[5:].strip()
                    if payload == "[DONE]":
                        break

                    try:
                        event = json.loads(payload)
                    except json.JSONDecodeError:
                        continue

                    stage_num = event.get("stage")
                    status = event.get("status")
                    data = event.get("data", {})

                    if status == "active":
                        update_stage(stage_num, "active")

                    elif status == "done":
                        result_data[stage_num] = data

                        if stage_num == 1:
                            update_stage(1, "done", f"Topic: {data.get('topic', '')[:40]}")

                        elif stage_num == 2:
                            sources = data.get("sources", [])
                            update_stage(2, "done", f"{len(sources)} sources found")

                        elif stage_num == 3:
                            chars = data.get("chars_scraped", 0)
                            update_stage(3, "done", f"{chars:,} chars scraped")

                        elif stage_num == 4:
                            update_stage(4, "done", "Research brief ready")

                        elif stage_num == 5:
                            update_stage(5, "done", "Outline complete!")

                    elif status == "error":
                        update_stage(stage_num, "error", data.get("error", "Unknown error"))
                        st.error(f"Stage {stage_num} failed: {data.get('error')}")
                        break

        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to backend. Make sure it's running: `uvicorn main:app --reload`")
            st.stop()
        except Exception as e:
            st.error(f"Unexpected error: {e}")
            st.stop()

    # ---------------------------------------------------------------- #
    #  Render results
    # ---------------------------------------------------------------- #

    with results_area.container():
        # Sources
        if 2 in result_data:
            with st.expander("🔍 Sources Found", expanded=False):
                sources = result_data[2].get("sources", [])
                for s in sources:
                    st.markdown(f"**{s.get('title', 'Untitled')}**")
                    if s.get("url"):
                        st.caption(s["url"])
                    if s.get("snippet"):
                        st.write(s["snippet"])
                    st.divider()

        # Facts
        if 3 in result_data:
            with st.expander("📄 Extracted Key Facts", expanded=False):
                st.markdown(result_data[3].get("facts", ""))

        # Brief
        if 4 in result_data:
            with st.expander("📋 Research Brief", expanded=True):
                brief_text = result_data[4].get("brief", "")
                st.markdown(brief_text)
                st.download_button(
                    "⬇️ Download Brief",
                    data=brief_text,
                    file_name=f"brief_{topic[:30].replace(' ', '_')}.md",
                    mime="text/markdown",
                )

        # Outline
        if 5 in result_data:
            with st.expander("🗂️ Content Outline", expanded=True):
                outline_text = result_data[5].get("outline", "")
                st.markdown(outline_text)
                st.download_button(
                    "⬇️ Download Outline",
                    data=outline_text,
                    file_name=f"outline_{topic[:30].replace(' ', '_')}.md",
                    mime="text/markdown",
                )

        if result_data:
            st.success("✅ Research complete! You can download the brief and outline above.")

elif run and not topic.strip():
    st.warning("Please enter a topic first.")
