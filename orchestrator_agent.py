"""
SwarmIQ - Orchestrator Agent
The master coordinator that plans, delegates, and synthesizes the swarm's work.
"""

import asyncio
import json
import time
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

from .base_agent import BaseAgent, AgentResult, AgentRole, AgentStatus
from .web_scraper_agent import WebScraperAgent
from .competitor_analyst_agent import CompetitorAnalystAgent
from .trend_analyst_agent import TrendAnalystAgent
from .sentiment_analyst_agent import SentimentAnalystAgent
from .report_writer_agent import ReportWriterAgent

import logging
logger = logging.getLogger(__name__)


PLANNING_PROMPT = """You are the orchestrator of a market intelligence agent swarm.
Given a research request, generate an optimized research plan.

Return JSON with this structure:
{
  "research_plan": {
    "primary_query": "refined search query",
    "market_segment": "specific market/industry",
    "search_queries": ["query1", "query2", "query3", "query4"],
    "known_competitors": ["comp1", "comp2"],
    "research_depth": "standard|deep",
    "focus_areas": ["area1", "area2"]
  }
}"""


class OrchestratorAgent(BaseAgent):
    """
    Master orchestrator for the SwarmIQ agent swarm.
    Plans the research strategy, coordinates parallel agent execution,
    handles failures, and synthesizes the final output.
    """

    def __init__(self, llm_client=None, on_progress: Optional[Callable] = None):
        super().__init__(
            name="OrchestratorAgent",
            role=AgentRole.ORCHESTRATOR,
            llm_client=llm_client,
            timeout=300
        )
        self.on_progress = on_progress  # Callback for streaming progress
        self.swarm_results: Dict[str, AgentResult] = {}

        # Initialize sub-agents
        self.web_scraper = WebScraperAgent(llm_client=llm_client)
        self.competitor_analyst = CompetitorAnalystAgent(llm_client=llm_client)
        self.trend_analyst = TrendAnalystAgent(llm_client=llm_client)
        self.sentiment_analyst = SentimentAnalystAgent(llm_client=llm_client)
        self.report_writer = ReportWriterAgent(llm_client=llm_client)

    async def _emit(self, event: str, data: Any):
        """Emit progress event to the callback."""
        if self.on_progress:
            await self.on_progress({"event": event, "data": data})

    async def run_research(self, query: str, market: str) -> AsyncGenerator[Dict, None]:
        """
        Main entry point. Runs the full swarm research pipeline
        and yields progress events as an async generator.
        """
        total_start = time.time()

        events = []

        async def collect_event(event):
            events.append(event)

        self.on_progress = collect_event

        # Yield events as they come in
        research_task = asyncio.create_task(
            self._run_pipeline(query, market)
        )

        # Poll for events while pipeline runs
        while not research_task.done():
            for event in events:
                yield event
            events.clear()
            await asyncio.sleep(0.1)

        # Get remaining events
        for event in events:
            yield event

        # Get final result
        try:
            final_result = research_task.result()
            yield {
                "event": "complete",
                "data": {
                    "result": final_result,
                    "total_time": round(time.time() - total_start, 2)
                }
            }
        except Exception as e:
            yield {
                "event": "error",
                "data": {"message": str(e)}
            }

    async def _run_pipeline(self, query: str, market: str) -> Dict:
        """Execute the full multi-agent pipeline."""

        # === PHASE 1: Planning ===
        await self._emit("agent_start", {
            "agent": "OrchestratorAgent",
            "phase": "planning",
            "message": f"Planning research strategy for: {query}"
        })

        research_plan = await self._create_research_plan(query, market)

        await self._emit("agent_complete", {
            "agent": "OrchestratorAgent",
            "phase": "planning",
            "data": research_plan
        })

        # === PHASE 2: Web Research (runs first, others depend on it) ===
        await self._emit("agent_start", {
            "agent": "WebScraperAgent",
            "phase": "web_research",
            "message": f"Searching web with {len(research_plan.get('search_queries', []))} queries..."
        })

        web_result = await self.web_scraper.execute({
            "query": research_plan.get("primary_query", query),
            "market": research_plan.get("market_segment", market),
            "search_queries": research_plan.get("search_queries", [query])
        })

        await self._emit("agent_complete", {
            "agent": "WebScraperAgent",
            "phase": "web_research",
            "success": web_result.success,
            "data": web_result.data,
            "time": round(web_result.execution_time, 2)
        })

        web_data = web_result.data if web_result.success else {}

        # === PHASE 3: Parallel Analysis (competitor + trend + sentiment) ===
        await self._emit("phase_start", {
            "phase": "parallel_analysis",
            "message": "Launching 3 specialist agents in parallel..."
        })

        competitor_task = asyncio.create_task(self.competitor_analyst.execute({
            "query": research_plan.get("primary_query", query),
            "market": research_plan.get("market_segment", market),
            "web_data": web_data,
            "competitors": research_plan.get("known_competitors", [])
        }))

        trend_task = asyncio.create_task(self.trend_analyst.execute({
            "query": research_plan.get("primary_query", query),
            "market": research_plan.get("market_segment", market),
            "web_data": web_data,
            "competitor_data": {}
        }))

        sentiment_task = asyncio.create_task(self.sentiment_analyst.execute({
            "query": research_plan.get("primary_query", query),
            "market": research_plan.get("market_segment", market),
            "web_data": web_data,
            "competitor_data": {}
        }))

        # Emit start events for each parallel agent
        for agent_name in ["CompetitorAnalystAgent", "TrendAnalystAgent", "SentimentAnalystAgent"]:
            await self._emit("agent_start", {
                "agent": agent_name,
                "phase": "parallel_analysis",
                "message": f"Running {agent_name}..."
            })

        # Wait for all parallel tasks
        competitor_result, trend_result, sentiment_result = await asyncio.gather(
            competitor_task, trend_task, sentiment_task,
            return_exceptions=True
        )

        # Handle potential exceptions from gather
        def safe_result(r, name):
            if isinstance(r, Exception):
                logger.error(f"{name} failed: {r}")
                return AgentResult(name, "unknown", False, {}, str(r))
            return r

        competitor_result = safe_result(competitor_result, "CompetitorAnalystAgent")
        trend_result = safe_result(trend_result, "TrendAnalystAgent")
        sentiment_result = safe_result(sentiment_result, "SentimentAnalystAgent")

        # Emit completion for parallel agents
        for result, agent_name in [
            (competitor_result, "CompetitorAnalystAgent"),
            (trend_result, "TrendAnalystAgent"),
            (sentiment_result, "SentimentAnalystAgent")
        ]:
            await self._emit("agent_complete", {
                "agent": agent_name,
                "success": result.success,
                "data": result.data,
                "time": round(result.execution_time, 2)
            })

        # === PHASE 4: Report Synthesis ===
        await self._emit("agent_start", {
            "agent": "ReportWriterAgent",
            "phase": "synthesis",
            "message": "Synthesizing all intelligence into final report..."
        })

        report_result = await self.report_writer.execute({
            "query": query,
            "market": market,
            "web_data": web_data,
            "competitor_data": competitor_result.data if competitor_result.success else {},
            "trend_data": trend_result.data if trend_result.success else {},
            "sentiment_data": sentiment_result.data if sentiment_result.success else {}
        })

        await self._emit("agent_complete", {
            "agent": "ReportWriterAgent",
            "phase": "synthesis",
            "success": report_result.success,
            "data": report_result.data,
            "time": round(report_result.execution_time, 2)
        })

        # === Compile Final Output ===
        return {
            "query": query,
            "market": market,
            "research_plan": research_plan,
            "agents": {
                "web_scraper": web_result.to_dict(),
                "competitor_analyst": competitor_result.to_dict(),
                "trend_analyst": trend_result.to_dict(),
                "sentiment_analyst": sentiment_result.to_dict(),
                "report_writer": report_result.to_dict()
            },
            "report": report_result.data.get("report", {}) if report_result.success else {},
            "swarm_metadata": {
                "agents_used": 5,
                "parallel_agents": 3,
                "all_succeeded": all([
                    web_result.success, competitor_result.success,
                    trend_result.success, sentiment_result.success, report_result.success
                ])
            }
        }

    async def _create_research_plan(self, query: str, market: str) -> Dict:
        """Use LLM to create an optimized research plan."""
        user_prompt = f"""
Research Request:
- Topic: {query}
- Market/Industry: {market}

Create an optimized research plan with specific search queries that will yield the best market intelligence.
Generate 4 diverse search queries covering: market overview, competitors, trends, and customer pain points.
"""
        response = await self.call_llm(PLANNING_PROMPT, user_prompt, json_mode=False)

        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(response[start:end])
                plan = parsed.get("research_plan", parsed)
                if plan.get("primary_query") or plan.get("search_queries"):
                    return plan
        except (json.JSONDecodeError, KeyError):
            pass

        # Fallback plan
        return {
            "primary_query": f"{query} market analysis 2026",
            "market_segment": market,
            "search_queries": [
                f"{query} market overview 2026",
                f"{query} top competitors {market}",
                f"{query} market trends growth forecast",
                f"{query} customer reviews problems"
            ],
            "known_competitors": [],
            "research_depth": "standard",
            "focus_areas": ["competition", "trends", "opportunities"]
        }

    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Required by BaseAgent - delegates to run_research."""
        query = task.get("query", "")
        market = task.get("market", "")
        result = await self._run_pipeline(query, market)
        return AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=True,
            data=result
        )

    def get_swarm_status(self) -> Dict:
        """Get status of all agents in the swarm."""
        return {
            "orchestrator": self.get_status(),
            "agents": {
                "web_scraper": self.web_scraper.get_status(),
                "competitor_analyst": self.competitor_analyst.get_status(),
                "trend_analyst": self.trend_analyst.get_status(),
                "sentiment_analyst": self.sentiment_analyst.get_status(),
                "report_writer": self.report_writer.get_status()
            }
        }
