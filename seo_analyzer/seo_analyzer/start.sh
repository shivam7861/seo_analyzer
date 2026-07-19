#!/bin/bash
# ─── AI SEO + GEO Analyzer - Startup Script ───────────────────────────────

set -e

# Colors
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${CYAN}"
echo "  ┌─────────────────────────────────────────┐"
echo "  │        AI SEO + GEO Analyzer            │"
echo "  │   FastAPI (backend) + Streamlit (UI)    │"
echo "  └─────────────────────────────────────────┘"
echo -e "${NC}"

# Load .env
if [ -f "$ROOT_DIR/.env" ]; then
    export $(grep -v '^#' "$ROOT_DIR/.env" | xargs)
    echo -e "${GREEN}✔ Loaded .env${NC}"
else
    echo -e "${YELLOW}⚠ No .env file found. Create one with GROQ_API_KEY.${NC}"
fi

# Check GROQ key
if [ -z "$GROQ_API_KEY" ] || [ "$GROQ_API_KEY" = "your_groq_api_key_here" ]; then
    echo -e "${YELLOW}⚠ GROQ_API_KEY not set. Edit .env before analyzing.${NC}"
fi

# Install deps if needed
if ! python -c "import fastapi" &>/dev/null; then
    echo -e "${CYAN}Installing dependencies...${NC}"
    pip install -r "$ROOT_DIR/requirements.txt" -q
fi

echo -e "${GREEN}✔ Starting FastAPI backend on http://localhost:8000${NC}"
cd "$ROOT_DIR"
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

sleep 2

echo -e "${GREEN}✔ Starting Streamlit frontend on http://localhost:8501${NC}"
streamlit run frontend/app.py --server.port 8501 --server.headless true &
FRONTEND_PID=$!

echo ""
echo -e "${CYAN}  App running at → http://localhost:8501${NC}"
echo -e "${CYAN}  API docs at    → http://localhost:8000/docs${NC}"
echo ""
echo "  Press Ctrl+C to stop both services."
echo ""

# Cleanup on exit
trap "echo ''; echo 'Shutting down...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

wait
