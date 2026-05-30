"""
SwarmIQ - FastAPI Application
Main API server with REST endpoints and WebSocket streaming.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import OrchestratorAgent, create_llm_client

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── App Setup ────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SwarmIQ - Market Intelligence Agent Swarm",
    description="Multi-agent AI system for market research and competitive intelligence",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# In-memory job store (use Redis in production)
jobs: Dict[str, Dict] = {}

# ─── Models ───────────────────────────────────────────────────────────────────

class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500, description="Research topic or question")
    market: str = Field(..., min_length=2, max_length=200, description="Target market or industry")

class ResearchJob(BaseModel):
    job_id: str
    query: str
    market: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict] = None
    error: Optional[str] = None

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Serve the frontend."""
    index_path = os.path.join(frontend_path, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return JSONResponse({
        "name": "SwarmIQ API",
        "version": "1.0.0",
        "docs": "/api/docs",
        "websocket": "ws://localhost:8000/ws/research"
    })

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    llm_client = create_llm_client()
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "ai_mode": "live" if llm_client else "mock",
        "agents": ["OrchestratorAgent", "WebScraperAgent", "CompetitorAnalystAgent",
                   "TrendAnalystAgent", "SentimentAnalystAgent", "ReportWriterAgent"],
        "version": "1.0.0"
    }

@app.post("/api/research", response_model=dict)
async def create_research_job(request: ResearchRequest, background_tasks: BackgroundTasks):
    """
    Create a new research job. Returns job_id immediately.
    Use WebSocket /ws/research/{job_id} for real-time updates,
    or poll GET /api/research/{job_id} for results.
    """
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "job_id": job_id,
        "query": request.query,
        "market": request.market,
        "status": "queued",
        "created_at": datetime.utcnow().isoformat(),
        "events": [],
        "result": None,
        "error": None
    }

    background_tasks.add_task(run_research_job, job_id, request.query, request.market)

    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Research job created. Connect to WebSocket for real-time updates.",
        "websocket_url": f"/ws/research/{job_id}",
        "poll_url": f"/api/research/{job_id}"
    }

@app.get("/api/research/{job_id}")
async def get_research_job(job_id: str):
    """Get the status and result of a research job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return jobs[job_id]

@app.get("/api/research")
async def list_jobs():
    """List all research jobs."""
    return {
        "jobs": [
            {
                "job_id": j["job_id"],
                "query": j["query"],
                "market": j["market"],
                "status": j["status"],
                "created_at": j["created_at"]
            }
            for j in sorted(jobs.values(), key=lambda x: x["created_at"], reverse=True)[:20]
        ],
        "total": len(jobs)
    }

@app.delete("/api/research/{job_id}")
async def delete_job(job_id: str):
    """Delete a research job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    del jobs[job_id]
    return {"message": f"Job {job_id} deleted"}

@app.get("/api/agents")
async def get_agents():
    """Get information about all available agents."""
    return {
        "agents": [
            {
                "name": "OrchestratorAgent",
                "role": "orchestrator",
                "description": "Master coordinator that plans research strategy and synthesizes results",
                "icon": "🧠"
            },
            {
                "name": "WebScraperAgent",
                "role": "web_scraper",
                "description": "Searches the web for real-time market data and news",
                "icon": "🌐"
            },
            {
                "name": "CompetitorAnalystAgent",
                "role": "competitor_analyst",
                "description": "Analyzes competitor positioning, pricing, strengths and weaknesses",
                "icon": "⚔️"
            },
            {
                "name": "TrendAnalystAgent",
                "role": "trend_analyst",
                "description": "Identifies market trends, growth signals, and future directions",
                "icon": "📈"
            },
            {
                "name": "SentimentAnalystAgent",
                "role": "sentiment_analyst",
                "description": "Analyzes market sentiment from news, reviews, and social signals",
                "icon": "💬"
            },
            {
                "name": "ReportWriterAgent",
                "role": "report_writer",
                "description": "Synthesizes all intelligence into executive-ready reports",
                "icon": "📋"
            }
        ]
    }

# ─── WebSocket ────────────────────────────────────────────────────────────────

@app.websocket("/ws/research")
async def websocket_research(websocket: WebSocket):
    """
    WebSocket endpoint for real-time research with streaming agent updates.
    Send: {"query": "...", "market": "..."}
    Receive: streaming agent events + final report
    """
    await websocket.accept()
    logger.info("WebSocket connected")

    try:
        # Receive research request
        data = await websocket.receive_json()
        query = data.get("query", "").strip()
        market = data.get("market", "").strip()

        if not query or not market:
            await websocket.send_json({
                "event": "error",
                "data": {"message": "Both 'query' and 'market' are required"}
            })
            return

        await websocket.send_json({
            "event": "started",
            "data": {
                "query": query,
                "market": market,
                "message": "SwarmIQ research initiated. 6 agents standing by.",
                "estimated_time": "30-90 seconds"
            }
        })

        # Run orchestrator and stream events
        llm_client = create_llm_client()
        orchestrator = OrchestratorAgent(llm_client=llm_client)

        async for event in orchestrator.run_research(query, market):
            try:
                await websocket.send_json(event)
            except Exception:
                break  # Client disconnected

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({
                "event": "error",
                "data": {"message": str(e)}
            })
        except Exception:
            pass

@app.websocket("/ws/research/{job_id}")
async def websocket_job(websocket: WebSocket, job_id: str):
    """WebSocket for a specific job - sends stored events then streams new ones."""
    await websocket.accept()

    if job_id not in jobs:
        await websocket.send_json({"event": "error", "data": {"message": "Job not found"}})
        return

    job = jobs[job_id]

    # Send already-captured events
    for event in job.get("events", []):
        await websocket.send_json(event)

    # If already complete, send final result and close
    if job["status"] == "completed":
        await websocket.send_json({"event": "complete", "data": {"result": job["result"]}})
        return

    # Wait for completion
    for _ in range(600):  # Max 60 seconds wait
        await asyncio.sleep(0.1)
        if jobs.get(job_id, {}).get("status") == "completed":
            await websocket.send_json({"event": "complete", "data": {"result": job["result"]}})
            break

# ─── Background Task ──────────────────────────────────────────────────────────

async def run_research_job(job_id: str, query: str, market: str):
    """Background task to run research and store results."""
    try:
        jobs[job_id]["status"] = "running"
        llm_client = create_llm_client()
        orchestrator = OrchestratorAgent(llm_client=llm_client)

        final_result = None
        async for event in orchestrator.run_research(query, market):
            jobs[job_id]["events"].append(event)
            if event.get("event") == "complete":
                final_result = event.get("data", {})

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["result"] = final_result
        jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
