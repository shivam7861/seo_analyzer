from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
import json
import httpx
from bs4 import BeautifulSoup
from groq import Groq
import os
from dotenv import load_dotenv
from pipeline import ResearchPipeline

load_dotenv()

app = FastAPI(title="AI Content Research Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
pipeline = ResearchPipeline(groq_client)


class ResearchRequest(BaseModel):
    topic: str
    num_sources: int = 5
    article_length: str = "medium"  # short=800w, medium=1500w, long=2500w


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/research/stream")
async def research_stream(req: ResearchRequest):
    """
    SSE streaming endpoint — yields pipeline stage updates as JSON lines.
    Each event: {"stage": int, "status": "active"|"done"|"error", "data": {...}}
    """
    if not req.topic.strip():
        raise HTTPException(400, "Topic cannot be empty")

    async def event_generator():
        async for event in pipeline.run(req.topic, req.num_sources, req.article_length):
            yield f"data: {json.dumps(event)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/research")
async def research_sync(req: ResearchRequest):
    """
    Non-streaming endpoint — returns full result at once.
    Useful for API integrations / testing.
    """
    if not req.topic.strip():
        raise HTTPException(400, "Topic cannot be empty")

    result = {}
    async for event in pipeline.run(req.topic, req.num_sources, req.article_length):
        if event.get("status") == "done":
            result[f"stage_{event['stage']}"] = event.get("data", {})
        if event.get("status") == "error":
            raise HTTPException(500, event.get("data", {}).get("error", "Pipeline error"))

    return result
