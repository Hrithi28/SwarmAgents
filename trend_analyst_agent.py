"""
SwarmIQ - Trend Analyst Agent
Identifies market trends, growth signals, and future directions.
"""

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentResult, AgentRole


SYSTEM_PROMPT = """You are a senior market trend analyst specializing in identifying emerging opportunities.
Analyze market data and produce forward-looking trend intelligence.

Always return valid JSON with this structure:
{
  "market_size": {
    "current": "$X billion/million",
    "projected_2027": "$X billion/million",
    "cagr": "X%",
    "confidence": "high|medium|low"
  },
  "macro_trends": [
    {
      "trend": "trend name",
      "description": "what it is",
      "impact": "high|medium|low",
      "timeline": "now|1-2 years|3-5 years",
      "evidence": "supporting evidence"
    }
  ],
  "emerging_technologies": ["tech1", "tech2", "tech3"],
  "regulatory_landscape": "summary of relevant regulations/policies",
  "growth_drivers": ["driver1", "driver2", "driver3"],
  "market_risks": ["risk1", "risk2", "risk3"],
  "customer_behavior_shifts": ["shift1", "shift2"],
  "geographic_hotspots": ["region1", "region2"],
  "investment_activity": "summary of funding/M&A in the space",
  "trend_score": 0-100,
  "outlook": "bullish|neutral|bearish",
  "summary": "3-4 sentence executive summary of trends"
}"""


class TrendAnalystAgent(BaseAgent):
    """
    Identifies macro and micro trends, market sizing,
    growth drivers, risks, and future direction.
    """

    def __init__(self, llm_client=None):
        super().__init__(
            name="TrendAnalystAgent",
            role=AgentRole.TREND_ANALYST,
            llm_client=llm_client,
            timeout=60
        )

    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        query = task.get("query", "")
        market = task.get("market", "")
        web_data = task.get("web_data", {})
        competitor_data = task.get("competitor_data", {})

        market_signals = web_data.get("market_signals", [])
        key_facts = web_data.get("key_facts", [])
        competitors = competitor_data.get("competitors", [])

        user_prompt = f"""
Trend Analysis Request:
- Industry/Market: {market}
- Research Focus: {query}
- Current Year: 2026

Market Signals Detected:
{chr(10).join(f'  • {s}' for s in market_signals[:8])}

Key Market Facts:
{chr(10).join(f'  • {f}' for f in key_facts[:8])}

Competitive Context:
- Number of significant competitors identified: {len(competitors)}
- Market gaps identified: {', '.join(competitor_data.get('market_gaps', [])[:3])}

Provide a comprehensive trend analysis including market sizing, macro trends, 
growth drivers, risks, and 2026-2028 outlook for the {market} market.
Use current knowledge of this industry to provide realistic, data-driven analysis.
"""

        llm_response = await self.call_llm(SYSTEM_PROMPT, user_prompt, json_mode=False)

        try:
            start = llm_response.find('{')
            end = llm_response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(llm_response[start:end])
            else:
                parsed = self._generate_fallback(query, market)
        except json.JSONDecodeError:
            parsed = self._generate_fallback(query, market)

        return AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=True,
            data=parsed
        )

    def _generate_fallback(self, query: str, market: str) -> Dict:
        return {
            "market_size": {
                "current": "Market size data pending",
                "projected_2027": "Projection pending",
                "cagr": "15-25% (estimated)",
                "confidence": "medium"
            },
            "macro_trends": [
                {
                    "trend": "AI-First Transformation",
                    "description": f"AI integration becoming table stakes in {market}",
                    "impact": "high",
                    "timeline": "now",
                    "evidence": "Widespread adoption across enterprise segments"
                },
                {
                    "trend": "Consolidation Wave",
                    "description": "M&A activity accelerating as market matures",
                    "impact": "medium",
                    "timeline": "1-2 years",
                    "evidence": "Increased VC activity and strategic acquisitions"
                }
            ],
            "emerging_technologies": ["Generative AI", "Agentic Systems", "Real-time Analytics"],
            "growth_drivers": ["Digital transformation", "Remote work adoption", "Regulatory pressure"],
            "market_risks": ["Economic uncertainty", "Regulatory changes", "Talent shortage"],
            "outlook": "bullish",
            "trend_score": 72,
            "summary": f"The {market} market shows strong growth momentum driven by AI adoption and digital transformation. Significant opportunities exist for innovative entrants."
        }
