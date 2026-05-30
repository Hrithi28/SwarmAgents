"""
SwarmIQ - Test Suite
Tests all agents and the orchestration pipeline.
Run: python -m pytest tests/ -v
"""

import asyncio
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents import (
    WebScraperAgent, CompetitorAnalystAgent, TrendAnalystAgent,
    SentimentAnalystAgent, ReportWriterAgent, OrchestratorAgent,
    AgentResult, AgentStatus
)


# ─── Fixtures ─────────────────────────────────────────────────────────────────

SAMPLE_QUERY = "AI-powered CRM software"
SAMPLE_MARKET = "B2B SaaS"

SAMPLE_WEB_DATA = {
    "key_facts": [
        "Market growing 25% YoY",
        "AI features now required by 70% of buyers",
        "SMB segment underserved"
    ],
    "companies_mentioned": ["Salesforce", "HubSpot", "Pipedrive"],
    "market_signals": ["Consolidation accelerating", "AI investment surging"],
    "summary": "Strong growth in AI CRM market with clear opportunity for innovation.",
    "raw_sources_count": 8
}

SAMPLE_COMPETITOR_DATA = {
    "competitors": [
        {
            "name": "Salesforce",
            "market_position": "leader",
            "threat_level": "high",
            "strengths": ["Brand", "Ecosystem"],
            "weaknesses": ["Complexity", "Price"]
        },
        {
            "name": "HubSpot",
            "market_position": "challenger",
            "threat_level": "medium",
            "strengths": ["UX", "Freemium"],
            "weaknesses": ["Enterprise limits"]
        }
    ],
    "market_gaps": ["AI-native SMB solution", "Simple onboarding"],
    "opportunity_areas": ["SMB segment", "Vertical CRM"]
}

SAMPLE_TREND_DATA = {
    "market_size": {"current": "$12B", "projected_2027": "$28B", "cagr": "28%"},
    "macro_trends": [
        {"trend": "AI-First CRM", "description": "AI now baseline", "impact": "high", "timeline": "now"},
        {"trend": "Consolidation", "description": "M&A wave underway", "impact": "medium", "timeline": "1-2 years"}
    ],
    "outlook": "bullish",
    "trend_score": 75,
    "growth_drivers": ["Digital transformation", "Remote work"],
    "market_risks": ["Economic uncertainty", "Big tech competition"]
}

SAMPLE_SENTIMENT_DATA = {
    "overall_sentiment": {"score": 45, "label": "positive", "confidence": "medium"},
    "sentiment_trend": "improving",
    "pain_points": ["Complex setup", "Hidden pricing", "Poor AI quality"],
    "positive_signals": ["Strong ROI stories", "Community growing"],
    "recommended_messaging": ["Lead with time-to-value", "Transparent pricing"]
}


# ─── Unit Tests ───────────────────────────────────────────────────────────────

class TestWebScraperAgent:
    def setup_method(self):
        self.agent = WebScraperAgent(llm_client=None)  # Mock mode

    def test_agent_initialized(self):
        assert self.agent.name == "WebScraperAgent"
        assert self.agent.role.value == "web_scraper"
        assert self.agent.status == AgentStatus.IDLE

    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        result = await self.agent.execute({
            "query": SAMPLE_QUERY,
            "market": SAMPLE_MARKET,
            "search_queries": [f"{SAMPLE_QUERY} market analysis"]
        })
        assert isinstance(result, AgentResult)
        assert result.agent_name == "WebScraperAgent"
        assert result.execution_time > 0

    @pytest.mark.asyncio
    async def test_mock_search_returns_data(self):
        results = self.agent._generate_mock_search_results(SAMPLE_QUERY, SAMPLE_MARKET)
        assert isinstance(results, list)
        assert len(results) > 0
        assert "url" in results[0]
        assert "title" in results[0]

    def test_get_status(self):
        status = self.agent.get_status()
        assert "name" in status
        assert "status" in status
        assert status["status"] == "idle"


class TestCompetitorAnalystAgent:
    def setup_method(self):
        self.agent = CompetitorAnalystAgent(llm_client=None)

    def test_agent_initialized(self):
        assert self.agent.name == "CompetitorAnalystAgent"
        assert self.agent.role.value == "competitor_analyst"

    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        result = await self.agent.execute({
            "query": SAMPLE_QUERY,
            "market": SAMPLE_MARKET,
            "web_data": SAMPLE_WEB_DATA,
            "competitors": ["Salesforce", "HubSpot"]
        })
        assert isinstance(result, AgentResult)
        assert result.success is True
        assert result.data is not None

    @pytest.mark.asyncio
    async def test_fallback_structure(self):
        fallback = self.agent._generate_structured_fallback(
            SAMPLE_QUERY, SAMPLE_MARKET, ["CompanyA", "CompanyB"]
        )
        assert "competitors" in fallback
        assert "market_gaps" in fallback
        assert "opportunity_areas" in fallback
        assert len(fallback["competitors"]) > 0


class TestTrendAnalystAgent:
    def setup_method(self):
        self.agent = TrendAnalystAgent(llm_client=None)

    def test_agent_initialized(self):
        assert self.agent.name == "TrendAnalystAgent"
        assert self.agent.role.value == "trend_analyst"

    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        result = await self.agent.execute({
            "query": SAMPLE_QUERY,
            "market": SAMPLE_MARKET,
            "web_data": SAMPLE_WEB_DATA,
            "competitor_data": SAMPLE_COMPETITOR_DATA
        })
        assert isinstance(result, AgentResult)
        assert result.success is True

    def test_fallback_structure(self):
        fallback = self.agent._generate_fallback(SAMPLE_QUERY, SAMPLE_MARKET)
        assert "market_size" in fallback
        assert "macro_trends" in fallback
        assert "outlook" in fallback
        assert "trend_score" in fallback
        assert 0 <= fallback["trend_score"] <= 100


class TestSentimentAnalystAgent:
    def setup_method(self):
        self.agent = SentimentAnalystAgent(llm_client=None)

    def test_agent_initialized(self):
        assert self.agent.name == "SentimentAnalystAgent"
        assert self.agent.role.value == "sentiment_analyst"

    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        result = await self.agent.execute({
            "query": SAMPLE_QUERY,
            "market": SAMPLE_MARKET,
            "web_data": SAMPLE_WEB_DATA,
            "competitor_data": SAMPLE_COMPETITOR_DATA
        })
        assert isinstance(result, AgentResult)
        assert result.success is True

    def test_fallback_structure(self):
        fallback = self.agent._generate_fallback(SAMPLE_QUERY, SAMPLE_MARKET, ["SalesforceAI"])
        assert "overall_sentiment" in fallback
        assert "pain_points" in fallback
        assert "positive_signals" in fallback
        score = fallback["overall_sentiment"]["score"]
        assert -100 <= score <= 100


class TestReportWriterAgent:
    def setup_method(self):
        self.agent = ReportWriterAgent(llm_client=None)

    def test_agent_initialized(self):
        assert self.agent.name == "ReportWriterAgent"
        assert self.agent.role.value == "report_writer"

    @pytest.mark.asyncio
    async def test_execute_returns_result(self):
        result = await self.agent.execute({
            "query": SAMPLE_QUERY,
            "market": SAMPLE_MARKET,
            "web_data": SAMPLE_WEB_DATA,
            "competitor_data": SAMPLE_COMPETITOR_DATA,
            "trend_data": SAMPLE_TREND_DATA,
            "sentiment_data": SAMPLE_SENTIMENT_DATA
        })
        assert isinstance(result, AgentResult)
        assert result.success is True
        assert result.data is not None

    def test_fallback_report_structure(self):
        fallback = self.agent._generate_fallback(
            SAMPLE_QUERY, SAMPLE_MARKET,
            SAMPLE_COMPETITOR_DATA, SAMPLE_TREND_DATA, SAMPLE_SENTIMENT_DATA
        )
        assert "report" in fallback
        report = fallback["report"]
        assert "title" in report
        assert "executive_summary" in report
        assert "top_3_insights" in report
        assert "strategic_recommendations" in report
        assert len(report["top_3_insights"]) > 0
        assert len(report["strategic_recommendations"]) > 0


# ─── Integration Tests ────────────────────────────────────────────────────────

class TestOrchestratorAgent:
    def setup_method(self):
        self.orchestrator = OrchestratorAgent(llm_client=None)

    def test_orchestrator_initialized(self):
        assert self.orchestrator.name == "OrchestratorAgent"
        assert self.orchestrator.role.value == "orchestrator"
        assert self.orchestrator.web_scraper is not None
        assert self.orchestrator.competitor_analyst is not None
        assert self.orchestrator.trend_analyst is not None
        assert self.orchestrator.sentiment_analyst is not None
        assert self.orchestrator.report_writer is not None

    def test_swarm_status(self):
        status = self.orchestrator.get_swarm_status()
        assert "orchestrator" in status
        assert "agents" in status
        assert len(status["agents"]) == 5

    @pytest.mark.asyncio
    async def test_create_research_plan(self):
        plan = await self.orchestrator._create_research_plan(SAMPLE_QUERY, SAMPLE_MARKET)
        assert isinstance(plan, dict)
        # Should have either LLM-generated or fallback fields
        assert "primary_query" in plan or "search_queries" in plan

    @pytest.mark.asyncio
    async def test_full_pipeline_mock_mode(self):
        """Full end-to-end test in mock mode (no API key needed)."""
        result = await self.orchestrator._run_pipeline(SAMPLE_QUERY, SAMPLE_MARKET)

        assert isinstance(result, dict)
        assert "query" in result
        assert "market" in result
        assert "agents" in result
        assert "report" in result
        assert "swarm_metadata" in result

        # Check all agents ran
        agents = result["agents"]
        assert "web_scraper" in agents
        assert "competitor_analyst" in agents
        assert "trend_analyst" in agents
        assert "sentiment_analyst" in agents
        assert "report_writer" in agents

        # Check metadata
        meta = result["swarm_metadata"]
        assert meta["agents_used"] == 5
        assert meta["parallel_agents"] == 3

    @pytest.mark.asyncio
    async def test_streaming_events(self):
        """Test that the async generator yields events."""
        events = []
        async for event in self.orchestrator.run_research(SAMPLE_QUERY, SAMPLE_MARKET):
            events.append(event)
            if event.get("event") == "complete":
                break

        assert len(events) > 0
        event_types = [e.get("event") for e in events]
        assert "complete" in event_types


# ─── Agent Message Tests ──────────────────────────────────────────────────────

class TestAgentMessage:
    def test_message_creation(self):
        from agents import AgentMessage
        msg = AgentMessage(
            sender="OrchestratorAgent",
            receiver="WebScraperAgent",
            content={"query": "test"},
            message_type="task"
        )
        assert msg.sender == "OrchestratorAgent"
        assert msg.timestamp is not None

    def test_message_serialization(self):
        from agents import AgentMessage
        msg = AgentMessage(
            sender="A", receiver="B", content="hello", message_type="task"
        )
        d = msg.to_dict()
        assert "sender" in d
        assert "timestamp" in d
        assert "content" in d


class TestAgentResult:
    def test_result_creation(self):
        result = AgentResult(
            agent_name="TestAgent",
            agent_role="test",
            success=True,
            data={"key": "value"}
        )
        assert result.success is True
        assert result.data["key"] == "value"

    def test_result_serialization(self):
        result = AgentResult(
            agent_name="TestAgent",
            agent_role="test",
            success=True,
            data={"key": "value"},
            execution_time=1.23
        )
        d = result.to_dict()
        assert "agent_name" in d
        assert "execution_time" in d
        assert d["execution_time"] == 1.23

    def test_failed_result(self):
        result = AgentResult(
            agent_name="TestAgent",
            agent_role="test",
            success=False,
            data=None,
            error="Connection timeout"
        )
        assert result.success is False
        assert result.error == "Connection timeout"


# ─── Retry Logic Tests ────────────────────────────────────────────────────────

class TestRetryLogic:
    @pytest.mark.asyncio
    async def test_agent_retries_on_failure(self):
        """Test that BaseAgent retries on transient failures."""
        agent = WebScraperAgent(llm_client=None)
        agent.max_retries = 2

        call_count = 0
        original_execute = agent._execute_task

        async def failing_once(task):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ConnectionError("Transient error")
            return await original_execute(task)

        agent._execute_task = failing_once

        result = await agent.execute({"query": "test", "market": "test", "search_queries": ["test"]})
        assert call_count == 2  # Failed once, succeeded on retry

    @pytest.mark.asyncio
    async def test_agent_fails_after_max_retries(self):
        """Test that agent gives up after max retries."""
        agent = WebScraperAgent(llm_client=None)
        agent.max_retries = 2

        async def always_fail(task):
            raise ValueError("Persistent error")

        agent._execute_task = always_fail

        result = await agent.execute({"query": "test", "market": "test"})
        assert result.success is False
        assert "Persistent error" in result.error
        assert agent.status == AgentStatus.FAILED


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
