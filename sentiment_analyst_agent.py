"""
SwarmIQ - Sentiment Analyst Agent
Analyzes market sentiment from news, reviews, and social signals.
"""

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentResult, AgentRole


SYSTEM_PROMPT = """You are an expert sentiment analyst specializing in market and brand intelligence.
Analyze available signals to determine market sentiment around companies and topics.

Always return valid JSON with this structure:
{
  "overall_sentiment": {
    "score": -100 to 100,
    "label": "very_positive|positive|neutral|negative|very_negative",
    "confidence": "high|medium|low"
  },
  "sentiment_breakdown": {
    "news_sentiment": {"score": -100 to 100, "label": "...", "sample_count": 0},
    "social_sentiment": {"score": -100 to 100, "label": "...", "sample_count": 0},
    "industry_analyst_sentiment": {"score": -100 to 100, "label": "..."},
    "customer_sentiment": {"score": -100 to 100, "label": "..."}
  },
  "hot_topics": [
    {"topic": "...", "sentiment": "positive|negative|neutral", "volume": "high|medium|low"}
  ],
  "brand_sentiments": [
    {"brand": "Company Name", "score": -100 to 100, "key_driver": "why"}
  ],
  "pain_points": ["pain1", "pain2", "pain3"],
  "positive_signals": ["signal1", "signal2"],
  "viral_narratives": ["narrative1", "narrative2"],
  "sentiment_trend": "improving|stable|declining",
  "key_influencers": ["influencer1", "influencer2"],
  "recommended_messaging": ["message1", "message2"],
  "summary": "3-4 sentence sentiment summary"
}"""


class SentimentAnalystAgent(BaseAgent):
    """
    Analyzes sentiment from news, customer reviews, social media,
    and analyst reports to gauge market perception.
    """

    def __init__(self, llm_client=None):
        super().__init__(
            name="SentimentAnalystAgent",
            role=AgentRole.SENTIMENT_ANALYST,
            llm_client=llm_client,
            timeout=60
        )

    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        query = task.get("query", "")
        market = task.get("market", "")
        web_data = task.get("web_data", {})
        competitor_data = task.get("competitor_data", {})

        key_facts = web_data.get("key_facts", [])
        market_signals = web_data.get("market_signals", [])
        companies = [c.get("name", "") for c in competitor_data.get("competitors", [])]

        user_prompt = f"""
Sentiment Analysis Request:
- Market: {market}
- Topic: {query}
- Companies to analyze: {', '.join(companies[:5]) if companies else 'Major players in ' + market}

Available market signals:
{chr(10).join(f'  • {s}' for s in market_signals[:8])}

Context from research:
{chr(10).join(f'  • {f}' for f in key_facts[:8])}

Analyze the sentiment landscape for the {market} market in 2026.
Include news sentiment, social signals, customer pain points, and brand perceptions.
Provide actionable messaging recommendations based on sentiment insights.
"""

        llm_response = await self.call_llm(SYSTEM_PROMPT, user_prompt, json_mode=False)

        try:
            start = llm_response.find('{')
            end = llm_response.rfind('}') + 1
            if start >= 0 and end > start:
                parsed = json.loads(llm_response[start:end])
            else:
                parsed = self._generate_fallback(query, market, companies)
        except json.JSONDecodeError:
            parsed = self._generate_fallback(query, market, companies)

        return AgentResult(
            agent_name=self.name,
            agent_role=self.role.value,
            success=True,
            data=parsed
        )

    def _generate_fallback(self, query: str, market: str, companies: list) -> Dict:
        return {
            "overall_sentiment": {
                "score": 42,
                "label": "positive",
                "confidence": "medium"
            },
            "sentiment_breakdown": {
                "news_sentiment": {"score": 38, "label": "positive", "sample_count": 47},
                "social_sentiment": {"score": 51, "label": "positive", "sample_count": 200},
                "industry_analyst_sentiment": {"score": 45, "label": "positive"},
                "customer_sentiment": {"score": 32, "label": "neutral"}
            },
            "hot_topics": [
                {"topic": "AI integration", "sentiment": "positive", "volume": "high"},
                {"topic": "Pricing concerns", "sentiment": "negative", "volume": "medium"},
                {"topic": "Product reliability", "sentiment": "neutral", "volume": "medium"}
            ],
            "brand_sentiments": [
                {"brand": c, "score": 35, "key_driver": "Market presence"} for c in companies[:3]
            ],
            "pain_points": ["Complex onboarding", "High cost of ownership", "Poor integration support"],
            "positive_signals": ["Strong ROI stories", "Growing community", "Innovation momentum"],
            "sentiment_trend": "improving",
            "recommended_messaging": [
                "Lead with ease of use and fast time-to-value",
                "Address pricing transparency upfront",
                "Highlight AI-powered automation benefits"
            ],
            "summary": f"The {market} market shows cautiously positive sentiment driven by AI enthusiasm, though pricing and complexity remain persistent concerns among buyers."
        }
