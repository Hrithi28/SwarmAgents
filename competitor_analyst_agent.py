"""
SwarmIQ - Competitor Analyst Agent
Analyzes competitor positioning, pricing, strengths, and weaknesses.
"""

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentResult, AgentRole


SYSTEM_PROMPT = """You are an elite competitive intelligence analyst with 15+ years of experience.
Analyze competitor data and produce structured, actionable intelligence.

Always return valid JSON with this exact structure:
{
  "competitors": [
    {
      "name": "Company Name",
      "website": "url or unknown",
      "market_position": "leader|challenger|follower|niche",
      "estimated_market_share": "X%",
      "key_products": ["product1", "product2"],
      "pricing_strategy": "premium|mid-market|budget|freemium",
      "pricing_range": "$X - $Y per month or unknown",
      "strengths": ["strength1", "strength2", "strength3"],
      "weaknesses": ["weakness1", "weakness2"],
      "target_customers": "description",
      "unique_differentiators": ["diff1", "diff2"],
      "recent_moves": ["move1", "move2"],
      "threat_level": "high|medium|low"
    }
  ],
  "market_gaps": ["gap1", "gap2", "gap3"],
  "competitive_dynamics": "summary of competitive landscape",
  "opportunity_areas": ["opportunity1", "opportunity2"],
  "recommended_positioning": "how to position against these competitors"
}"""


class CompetitorAnalystAgent(BaseAgent):
    """
    Analyzes competitors: their products, pricing, positioning,
    strengths/weaknesses, and strategic moves.
    """

    def __init__(self, llm_client=None):
        super().__init__(
            name="CompetitorAnalystAgent",
            role=AgentRole.COMPETITOR_ANALYST,
            llm_client=llm_client,
            timeout=60
        )

    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        query = task.get("query", "")
        market = task.get("market", "")
        web_data = task.get("web_data", {})
        known_competitors = task.get("competitors", [])

        # Extract companies from web data
        companies_from_web = web_data.get("companies_mentioned", [])
        key_facts = web_data.get("key_facts", [])
        all_companies = list(set(companies_from_web + known_competitors))

        user_prompt = f"""
Competitive Analysis Request:
- Market/Industry: {market}
- Research Topic: {query}
- Companies Identified: {', '.join(all_companies) if all_companies else 'Identify from context'}
- Market Intelligence Available:
  {chr(10).join(f'  - {fact}' for fact in key_facts[:10])}
- Additional Context: {web_data.get('summary', 'No additional context')}
- Market Signals: {', '.join(web_data.get('market_signals', []))}

Perform a thorough competitive analysis. Identify the top 3-5 competitors and provide detailed intelligence.
If specific competitor data isn't available, use your knowledge of the {market} industry to provide realistic analysis.
"""

        llm_response = await self.call_llm(SYSTEM_PROMPT, user_prompt, json_mode=False)

        try:
            start = llm_response.find('{')
            end = llm_response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(llm_response[start:end])
            else:
                parsed = self._generate_structured_fallback(query, market, all_companies)
        except json.JSONDecodeError:
            parsed = self._generate_structured_fallback(query, market, all_companies)

        return AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=True,
            data=parsed
        )

    def _generate_structured_fallback(self, query: str, market: str, companies: list) -> Dict:
        """Fallback structure when LLM response isn't parseable."""
        return {
            "competitors": [
                {
                    "name": company,
                    "market_position": "challenger",
                    "strengths": ["Established brand", "Wide distribution"],
                    "weaknesses": ["Limited AI integration", "Legacy tech stack"],
                    "threat_level": "medium"
                }
                for company in (companies[:3] if companies else ["Market Leader A", "Challenger B", "Niche Player C"])
            ],
            "market_gaps": [
                f"AI-native solutions in {market}",
                "Real-time analytics and insights",
                "Affordable enterprise-grade tools"
            ],
            "competitive_dynamics": f"The {market} market is moderately competitive with room for AI-first entrants.",
            "opportunity_areas": ["Underserved SMB segment", "AI automation layer", "Vertical specialization"],
            "recommended_positioning": f"Position as the AI-first, insight-driven solution in {market}"
        }
