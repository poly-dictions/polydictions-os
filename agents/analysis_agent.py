"""
Analysis Agent
Analyzes prediction markets and provides trading recommendations
"""

import json
from typing import Optional, Dict, Any, List

from .base import BaseAgent
from ..providers import PolymarketProvider, FactsAIProvider, AnthropicProvider
from ..config.prompts import MARKET_ANALYSIS_PROMPT


class AnalysisAgent(BaseAgent):
    """
    Market analysis agent that evaluates prediction markets

    Pipeline:
    1. Fetch market data from Polymarket
    2. Research context with FactsAI
    3. Analyze with Claude
    4. Return trading recommendation
    """

    def __init__(
        self,
        polymarket: PolymarketProvider,
        factsai: FactsAIProvider,
        anthropic: AnthropicProvider
    ):
        """
        Initialize analysis agent

        Args:
            polymarket: Polymarket provider instance
            factsai: FactsAI provider instance
            anthropic: Anthropic provider instance
        """
        super().__init__(name="AnalysisAgent")

        self.polymarket = polymarket
        self.factsai = factsai
        self.anthropic = anthropic

    async def analyze_market(
        self,
        market: Dict[str, Any],
        research: str = None
    ) -> Dict[str, Any]:
        """
        Analyze a single market

        Args:
            market: Market data from Polymarket
            research: Optional pre-fetched research

        Returns:
            Analysis result with recommendation
        """
        title = market.get("question", market.get("title", "Unknown"))
        prices = self.polymarket.parse_outcome_prices(market)

        self.log(f"Analyzing: {title[:50]}...")

        # Get research if not provided
        if not research:
            self.log("Fetching research...")
            research, _ = await self.factsai.research(title)

        if not research:
            return {
                "market": title,
                "error": "Failed to get research",
                "action": "HOLD",
                "confidence": 0
            }

        # Build analysis prompt
        prompt = MARKET_ANALYSIS_PROMPT.format(
            title=title,
            yes_price=prices["yes_price"],
            no_price=prices["no_price"],
            volume=market.get("volume", "N/A"),
            research=research[:3000]  # Limit research length
        )

        # Get Claude analysis
        self.log("Getting Claude analysis...")
        response = await self.anthropic.complete(prompt, max_tokens=500)

        if not response:
            return {
                "market": title,
                "error": "Failed to get AI analysis",
                "action": "HOLD",
                "confidence": 0
            }

        # Try to parse JSON response
        try:
            # Find JSON in response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                result = json.loads(response[start:end])
                result["market"] = title
                result["prices"] = prices
                return result
        except json.JSONDecodeError:
            pass

        # Fallback: extract key info from text
        response_lower = response.lower()

        action = "HOLD"
        if "buy yes" in response_lower or "buy_yes" in response_lower:
            action = "BUY_YES"
        elif "buy no" in response_lower or "buy_no" in response_lower:
            action = "BUY_NO"

        return {
            "market": title,
            "prices": prices,
            "action": action,
            "confidence": 50,
            "reasoning": response[:500],
            "raw_response": response
        }

    async def analyze_markets(
        self,
        markets: List[Dict[str, Any]],
        max_concurrent: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple markets

        Args:
            markets: List of market data
            max_concurrent: Max concurrent analyses

        Returns:
            List of analysis results
        """
        import asyncio

        results = []
        semaphore = asyncio.Semaphore(max_concurrent)

        async def analyze_with_limit(market):
            async with semaphore:
                return await self.analyze_market(market)

        tasks = [analyze_with_limit(m) for m in markets]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return [
            r if isinstance(r, dict) else {"error": str(r)}
            for r in results
        ]

    async def find_opportunities(
        self,
        min_confidence: int = 70,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Find trading opportunities in top markets

        Args:
            min_confidence: Minimum confidence threshold
            limit: Number of markets to analyze

        Returns:
            List of opportunities with recommendations
        """
        self.log(f"Scanning {limit} markets for opportunities...")

        # Get top markets by volume
        markets = await self.polymarket.get_markets(limit=limit, order="volume")

        if not markets:
            self.log("Failed to fetch markets", "ERROR")
            return []

        self.log(f"Analyzing {len(markets)} markets...")

        # Analyze all markets
        results = await self.analyze_markets(markets)

        # Filter to high-confidence opportunities
        opportunities = [
            r for r in results
            if r.get("confidence", 0) >= min_confidence
            and r.get("action") != "HOLD"
        ]

        self.log(f"Found {len(opportunities)} opportunities")
        return opportunities

    async def process(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single market analysis request"""
        market = data.get("market")
        if not market:
            return None

        return await self.analyze_market(market)

    async def run_once(self) -> int:
        """Run one scan for opportunities"""
        opportunities = await self.find_opportunities()
        return len(opportunities)
