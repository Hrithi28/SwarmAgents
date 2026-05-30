# ⬡ SwarmIQ — Market Intelligence Agent Swarm

> **Microsoft Build AI Hackathon 2026** · Track: **Agent Swarms**  
> Multi-agent AI system for real-time market research and competitive intelligence

[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=flat-square)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?style=flat-square)](https://fastapi.tiangolo.com)
[![Azure OpenAI](https://img.shields.io/badge/Azure-OpenAI%20GPT--4o-orange?style=flat-square)](https://azure.microsoft.com/en-us/products/ai-services/openai-service)
[![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](LICENSE)

---

## 🎯 Problem Statement

Market research is slow, expensive, and fragmented. Analysts spend days collecting competitor data, reading reports, and synthesizing insights — only to produce static documents that are stale by the time they're read.

**SwarmIQ** deploys a coordinated swarm of 6 specialized AI agents that work in parallel to deliver executive-grade market intelligence in under 90 seconds.

---

## 🏗️ Architecture

```
User Query
    │
    ▼
OrchestratorAgent (plans strategy, coordinates swarm)
    │
    ├──► WebScraperAgent (real-time web data)
    │         │
    │    [Web Data]
    │         │
    ├──────────────────────────────────┐
    │                                  │
    ├──► CompetitorAnalystAgent        │ (parallel)
    ├──► TrendAnalystAgent             │ (parallel)
    └──► SentimentAnalystAgent         │ (parallel)
              │
         [All Intelligence]
              │
              ▼
         ReportWriterAgent
              │
              ▼
     Executive Intelligence Report
```

### Agent Roles

| Agent | Role | Responsibility |
|---|---|---|
| 🧠 **OrchestratorAgent** | Master Coordinator | Plans research strategy, dispatches tasks, synthesizes results |
| 🌐 **WebScraperAgent** | Data Collector | Searches & fetches real-time market data from the web |
| ⚔️ **CompetitorAnalystAgent** | Competitive Intel | Maps competitor positioning, pricing, strengths/weaknesses |
| 📈 **TrendAnalystAgent** | Market Sizing | Identifies macro trends, CAGR, growth drivers, risks |
| 💬 **SentimentAnalystAgent** | Sentiment Analysis | Reads market perception, pain points, buyer signals |
| 📋 **ReportWriterAgent** | Synthesis | Produces executive-ready intelligence reports |

### Swarm Execution Model

- **Phase 1 — Sequential:** Orchestrator plans → Web Scraper collects data
- **Phase 2 — Parallel:** Competitor + Trend + Sentiment analysts run concurrently (3 agents simultaneously)
- **Phase 3 — Sequential:** Report Writer synthesizes all intelligence

This design reduces total runtime by ~60% versus sequential execution.

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| **AI Intelligence** | Azure OpenAI GPT-4o |
| **Agent Framework** | Custom Python async agent system |
| **Backend API** | FastAPI + WebSockets (real-time streaming) |
| **Web Research** | aiohttp + DuckDuckGo (no API key required) |
| **Frontend** | Vanilla HTML/CSS/JS (zero dependencies) |
| **Containerization** | Docker + Docker Compose |
| **Microsoft Stack** | Azure OpenAI, Azure Container Apps compatible |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Azure OpenAI API key (or OpenAI API key)

### 1. Clone & Install

```bash
git clone https://github.com/YOUR_TEAM/swarmiq.git
cd swarmiq

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your Azure OpenAI credentials
```

```env
AZURE_OPENAI_API_KEY=your_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-01
```

> **Note:** SwarmIQ runs in **mock mode** without an API key — all agents produce structured placeholder data so the full system can be demonstrated without credentials.

### 3. Run

```bash
uvicorn api.main:app --reload --port 8000
```

Open `http://localhost:8000` in your browser.

### 4. Docker (Alternative)

```bash
docker-compose up --build
```

---

## 📡 API Reference

### REST Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check + AI mode status |
| `POST` | `/api/research` | Create research job (async) |
| `GET` | `/api/research/{job_id}` | Poll job status & result |
| `GET` | `/api/research` | List all jobs |
| `DELETE` | `/api/research/{job_id}` | Delete a job |
| `GET` | `/api/agents` | List all agents & descriptions |

### WebSocket (Real-time Streaming)

```
ws://localhost:8000/ws/research
```

**Send:**
```json
{
  "query": "AI-powered CRM software",
  "market": "B2B SaaS"
}
```

**Receive stream of events:**
```json
{ "event": "started", "data": { "query": "...", "estimated_time": "30-90 seconds" } }
{ "event": "agent_start", "data": { "agent": "WebScraperAgent", "message": "Searching..." } }
{ "event": "agent_complete", "data": { "agent": "WebScraperAgent", "time": 4.2 } }
{ "event": "complete", "data": { "result": { ... }, "total_time": 52.3 } }
```

### Example: cURL

```bash
# Create a research job
curl -X POST http://localhost:8000/api/research \
  -H "Content-Type: application/json" \
  -d '{"query": "AI-powered CRM", "market": "B2B SaaS"}'

# Poll for result
curl http://localhost:8000/api/research/{job_id}
```

### Example: Python

```python
import asyncio
import websockets
import json

async def research():
    async with websockets.connect("ws://localhost:8000/ws/research") as ws:
        await ws.send(json.dumps({
            "query": "electric vehicle charging infrastructure",
            "market": "Clean Energy"
        }))
        async for message in ws:
            event = json.loads(message)
            print(f"[{event['event']}]", event.get('data', {}).get('message', ''))
            if event['event'] == 'complete':
                report = event['data']['result']['report']
                print(report['executive_summary'])
                break

asyncio.run(research())
```

---

## 📊 Output Structure

SwarmIQ produces a structured JSON report:

```json
{
  "report": {
    "title": "Market Intelligence Report: AI CRM in B2B SaaS",
    "executive_summary": "...",
    "market_snapshot": {
      "size": "$12B", "growth_rate": "28% CAGR", "maturity": "growing"
    },
    "top_3_insights": [
      { "insight": "...", "implication": "...", "urgency": "high" }
    ],
    "competitive_summary": "...",
    "opportunity_matrix": [
      { "opportunity": "...", "effort": "low", "impact": "high", "timeline": "1-3 months" }
    ],
    "risk_register": [
      { "risk": "...", "probability": "medium", "impact": "high", "mitigation": "..." }
    ],
    "strategic_recommendations": [
      { "recommendation": "...", "rationale": "...", "kpi": "...", "owner": "..." }
    ]
  },
  "agents": { ... },
  "swarm_metadata": { "agents_used": 5, "parallel_agents": 3 }
}
```

---

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run full test suite
python -m pytest tests/ -v

# Run specific test class
python -m pytest tests/test_agents.py::TestOrchestratorAgent -v

# Run integration test (full pipeline)
python -m pytest tests/test_agents.py::TestOrchestratorAgent::test_full_pipeline_mock_mode -v -s
```

**Test coverage includes:**
- Unit tests for all 6 agents
- Agent retry logic and failure handling
- Full pipeline integration test (mock mode, no API key required)
- WebSocket streaming event validation
- Message/Result serialization

---

## 📁 Project Structure

```
swarmiq/
├── agents/
│   ├── __init__.py
│   ├── base_agent.py          # Abstract base class with retry logic
│   ├── llm_client.py          # Azure OpenAI client factory
│   ├── orchestrator_agent.py  # Master coordinator
│   ├── web_scraper_agent.py   # Web research agent
│   ├── competitor_analyst_agent.py
│   ├── trend_analyst_agent.py
│   ├── sentiment_analyst_agent.py
│   └── report_writer_agent.py
├── api/
│   └── main.py                # FastAPI app + WebSocket
├── frontend/
│   └── index.html             # Dashboard UI
├── tests/
│   ├── conftest.py
│   └── test_agents.py         # Full test suite
├── docs/
│   └── architecture.md        # Architecture diagram
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## 🧠 AI Tools Used

| Tool | Usage |
|---|---|
| **Azure OpenAI GPT-4o** | Core intelligence for all 6 agents (planning, analysis, synthesis) |
| **GitHub Copilot** | Code assistance during development |

All AI usage is disclosed per hackathon guidelines. Human engineering drives architecture design, agent coordination logic, and system integration.

---

## 🔑 Key Design Decisions

**1. Async-first architecture**  
All agents use Python `asyncio`, enabling true parallel execution in Phase 2. The Orchestrator dispatches Competitor, Trend, and Sentiment agents simultaneously using `asyncio.gather()`, reducing total wall-clock time by ~60%.

**2. Graceful degradation**  
Every agent has a structured fallback that returns realistic mock data when the LLM is unavailable or returns unparseable output. The system never crashes — it degrades gracefully.

**3. WebSocket streaming**  
The frontend receives real-time agent events via WebSocket, making the swarm's parallel activity visible to the user. This was a deliberate UX decision to make the AI's work transparent.

**4. Structured JSON contracts**  
Each agent produces strictly-typed JSON output. The Orchestrator passes upstream results downstream, building a rich context for each agent without redundant API calls.

**5. Separation of concerns**  
Each agent has exactly one job. The `BaseAgent` handles all cross-cutting concerns (retry logic, timeouts, logging, timing), keeping specialist agents clean and focused.

---

## 👥 Team

| Name | Role |
|---|---|
| [Your Name] | Full-stack + AI Architecture |
| [Teammate 2] | Agent Design + Prompt Engineering |
| [Teammate 3] | Frontend + DevOps |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built for Microsoft Build AI Hackathon 2026 · Agent Swarms Track*
