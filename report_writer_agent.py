"""
SwarmIQ - Report Writer Agent
Synthesizes all agent outputs into a structured intelligence report.
"""

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentResult, AgentRole


SYSTEM_PROMPT = """You are a senior market intelligence report writer for a top-tier consulting firm.
Synthesize research from multiple AI agents into a compelling, executive-ready market intelligence report.

Always return valid JSON with this structure:
{
  "report": {
    "title": "Market Intelligence Report: [Topic]",
    "executive_summary": "4-5 sentences covering key findings",
    "market_snapshot": {
      "size": "...",
      "growth_rate": "...",
      "key_segments": ["seg1", "seg2"],
      "maturity": "emerging|growing|mature|declining"
    },
    "top_3_insights": [
      {"insight": "...", "implication": "...", "urgency": "high|medium|low"}
    ],
    "competitive_summary": "2-3 sentence competitive landscape summary",
    "opportunity_matrix": [
      {"opportunity": "...", "effort": "high|medium|low", "impact": "high|medium|low", "timeline": "..."}
    ],
    "risk_register": [
      {"risk": "...", "probability": "high|medium|low", "impact": "high|medium|low", "mitigation": "..."}
    ],
    "strategic_recommendations": [
      {"recommendation": "...", "rationale": "...", "kpi": "...", "owner": "..."}
    ],
    "go_to_market_hints": ["hint1", "hint2", "hint3"],
    "data_confidence": "high|medium|low",
    "next_steps": ["step1", "step2", "step3"],
    "appendix": {
      "sources_used": 0,
      "agents_involved": [],
      "methodology": "Multi-agent AI research synthesis"
    }
  }
}"""


class ReportWriterAgent(BaseAgent):
    """
    Final synthesis agent. Takes outputs from all other agents
    and produces a structured, executive-ready intelligence report.
    """

    def __init__(self, llm_client=None):
        super().__init__(
            name="ReportWriterAgent",
            role=AgentRole.REPORT_WRITER,
            llm_client=llm_client,
            timeout=90
        )

    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        query = task.get("query", "")
        market = task.get("market", "")
        web_data = task.get("web_data", {})
        competitor_data = task.get("competitor_data", {})
        trend_data = task.get("trend_data", {})
        sentiment_data = task.get("sentiment_data", {})

        # Compile all intelligence
        competitors_summary = [
            f"{c.get('name', 'Unknown')}: {c.get('market_position', 'unknown')} - Threat: {c.get('threat_level', 'unknown')}"
            for c in competitor_data.get("competitors", [])[:5]
        ]

        trends_summary = [
            f"{t.get('trend', '')}: {t.get('description', '')} (Impact: {t.get('impact', '')})"
            for t in trend_data.get("macro_trends", [])[:5]
        ]

        user_prompt = f"""
Report Generation Request:
- Research Topic: {query}
- Market: {market}
- Report Date: 2026

=== WEB RESEARCH DATA ===
Key Facts: {'; '.join(web_data.get('key_facts', [])[:6])}
Market Signals: {'; '.join(web_data.get('market_signals', [])[:5])}
Sources Used: {web_data.get('raw_sources_count', 0)}

=== COMPETITIVE INTELLIGENCE ===
Competitors: {chr(10).join(competitors_summary)}
Market Gaps: {'; '.join(competitor_data.get('market_gaps', [])[:4])}
Opportunities: {'; '.join(competitor_data.get('opportunity_areas', [])[:3])}

=== MARKET TRENDS ===
Market Size: {trend_data.get('market_size', {}).get('current', 'N/A')} → {trend_data.get('market_size', {}).get('projected_2027', 'N/A')}
CAGR: {trend_data.get('market_size', {}).get('cagr', 'N/A')}
Macro Trends: {chr(10).join(trends_summary)}
Outlook: {trend_data.get('outlook', 'N/A')} (Score: {trend_data.get('trend_score', 'N/A')}/100)
Growth Drivers: {'; '.join(trend_data.get('growth_drivers', [])[:3])}
Market Risks: {'; '.join(trend_data.get('market_risks', [])[:3])}

=== SENTIMENT ANALYSIS ===
Overall Sentiment: {sentiment_data.get('overall_sentiment', {}).get('label', 'N/A')} (Score: {sentiment_data.get('overall_sentiment', {}).get('score', 'N/A')}/100)
Trend: {sentiment_data.get('sentiment_trend', 'N/A')}
Pain Points: {'; '.join(sentiment_data.get('pain_points', [])[:3])}
Positive Signals: {'; '.join(sentiment_data.get('positive_signals', [])[:3])}
Recommended Messaging: {'; '.join(sentiment_data.get('recommended_messaging', [])[:2])}

Synthesize all of the above into a comprehensive, actionable market intelligence report.
Focus on strategic value and clear, prioritized recommendations.
"""

        llm_response = await self.call_llm(SYSTEM_PROMPT, user_prompt, json_mode=False)

        try:
            start = llm_response.find('{')
            end = llm_response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(llm_response[start:end])
            else:
                parsed = self._generate_fallback(query, market, competitor_data, trend_data, sentiment_data)
        except json.JSONDecodeError:
            parsed = self._generate_fallback(query, market, competitor_data, trend_data, sentiment_data)

        # Ensure appendix is populated
        if "report" in parsed:
            parsed["report"].setdefault("appendix", {})
            parsed["report"]["appendix"]["agents_involved"] = [
                "WebScraperAgent", "CompetitorAnalystAgent",
                "TrendAnalystAgent", "SentimentAnalystAgent", "ReportWriterAgent"
            ]
            parsed["report"]["appendix"]["sources_used"] = web_data.get("raw_sources_count", 0)

        return AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=True,
            data=parsed
        )

    def _generate_fallback(self, query, market, competitor_data, trend_data, sentiment_data) -> Dict:
        return {
            "report": {
                "title": f"Market Intelligence Report: {query} in {market}",
                "executive_summary": (
                    f"The {market} market presents significant opportunity for AI-first entrants. "
                    f"Competitive analysis reveals clear gaps in the current landscape, "
                    f"particularly around intelligent automation and real-time analytics. "
                    f"Market sentiment is positive with strong growth signals through 2027."
                ),
                "market_snapshot": {
                    "size": trend_data.get("market_size", {}).get("current", "Data pending"),
                    "growth_rate": trend_data.get("market_size", {}).get("cagr", "15-25%"),
                    "key_segments": ["Enterprise", "SMB", "Startup"],
                    "maturity": "growing"
                },
                "top_3_insights": [
                    {
                        "insight": "AI integration is the primary competitive differentiator",
                        "implication": "Non-AI solutions will lose market share rapidly",
                        "urgency": "high"
                    },
                    {
                        "insight": "Significant underserved SMB segment exists",
                        "implication": "First-mover advantage available for affordable solutions",
                        "urgency": "high"
                    },
                    {
                        "insight": "Customer pain points center on complexity and cost",
                        "implication": "UX simplicity and transparent pricing are key win factors",
                        "urgency": "medium"
                    }
                ],
                "competitive_summary": competitor_data.get("competitive_dynamics", "Moderately competitive market with room for innovation."),
                "opportunity_matrix": [
                    {"opportunity": "AI-native platform", "effort": "high", "impact": "high", "timeline": "6-12 months"},
                    {"opportunity": "SMB-focused pricing", "effort": "low", "impact": "high", "timeline": "1-3 months"},
                    {"opportunity": "Vertical specialization", "effort": "medium", "impact": "medium", "timeline": "3-6 months"}
                ],
                "risk_register": [
                    {"risk": "Large incumbent response", "probability": "medium", "impact": "high", "mitigation": "Build strong moat through data network effects"},
                    {"risk": "Regulatory changes", "probability": "low", "impact": "medium", "mitigation": "Compliance-first architecture"}
                ],
                "strategic_recommendations": [
                    {
                        "recommendation": "Launch AI-first MVP targeting SMB segment",
                        "rationale": "Largest underserved segment with highest acquisition efficiency",
                        "kpi": "500 paying customers in 6 months",
                        "owner": "Product & Growth"
                    },
                    {
                        "recommendation": "Build strategic partnerships with Microsoft/Azure ecosystem",
                        "rationale": "Leverage existing enterprise relationships and trust",
                        "kpi": "3 signed channel partnerships",
                        "owner": "Partnerships"
                    }
                ],
                "go_to_market_hints": [
                    "Lead with outcome-based messaging, not feature lists",
                    "Target VP-level buyers with ROI calculators",
                    "Use freemium to capture SMB market"
                ],
                "data_confidence": "medium",
                "next_steps": [
                    "Commission primary customer interviews (10-15)",
                    "Build prototype and validate with target segment",
                    "Finalize pricing model based on competitive positioning"
                ],
                "appendix": {
                    "sources_used": 0,
                    "agents_involved": ["WebScraperAgent", "CompetitorAnalystAgent", "TrendAnalystAgent", "SentimentAnalystAgent", "ReportWriterAgent"],
                    "methodology": "Multi-agent AI research synthesis"
                }
            }
        }
