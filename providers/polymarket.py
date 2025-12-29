"""
Polymarket Provider
Market data from Polymarket Gamma API
https://polymarket.com
"""

import aiohttp
from typing import Optional, List, Dict, Any


class PolymarketProvider:
    """Polymarket Gamma API client for market data"""

    GAMMA_API = "https://gamma-api.polymarket.com"
    CLOB_API = "https://clob.polymarket.com"

    def __init__(self, timeout: int = 30):
        """
        Initialize Polymarket provider

        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout

    async def get_events(
        self,
        limit: int = 100,
        active: bool = True,
        closed: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Fetch events from Polymarket

        Args:
            limit: Maximum number of events
            active: Include active events
            closed: Include closed events

        Returns:
            List of event dictionaries
        """
        url = f"{self.GAMMA_API}/events"
        params = {
            "limit": limit,
            "active": str(active).lower(),
            "closed": str(closed).lower()
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=self.timeout) as resp:
                    if resp.status == 200:
                        return await resp.json()
        except Exception as e:
            print(f"Polymarket API error: {e}")

        return []

    async def get_event_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific event by slug

        Args:
            slug: Event slug (e.g., "presidential-election-winner-2024")

        Returns:
            Event data or None
        """
        url = f"{self.GAMMA_API}/events"
        params = {"slug": slug}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=self.timeout) as resp:
                    if resp.status == 200:
                        events = await resp.json()
                        if events and len(events) > 0:
                            return events[0]
        except Exception as e:
            print(f"Polymarket API error: {e}")

        return None

    async def get_markets(
        self,
        limit: int = 100,
        order: str = "volume",
        ascending: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Fetch markets from Polymarket

        Args:
            limit: Maximum number of markets
            order: Sort field (volume, liquidity, etc.)
            ascending: Sort direction

        Returns:
            List of market dictionaries
        """
        url = f"{self.GAMMA_API}/markets"
        params = {
            "limit": limit,
            "order": order,
            "ascending": str(ascending).lower()
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=self.timeout) as resp:
                    if resp.status == 200:
                        return await resp.json()
        except Exception as e:
            print(f"Polymarket API error: {e}")

        return []

    async def search_markets(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Search markets by keyword

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching markets
        """
        # Gamma API doesn't have direct search, so we fetch and filter
        markets = await self.get_markets(limit=500)

        query_lower = query.lower()
        matching = []

        for market in markets:
            title = market.get("question", "").lower()
            description = market.get("description", "").lower()

            if query_lower in title or query_lower in description:
                matching.append(market)

            if len(matching) >= limit:
                break

        return matching

    async def get_market_prices(self, condition_id: str) -> Optional[Dict[str, float]]:
        """
        Get current prices for a market

        Args:
            condition_id: Market condition ID

        Returns:
            Dict with yes_price and no_price, or None
        """
        url = f"{self.CLOB_API}/prices"
        params = {"condition_id": condition_id}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=self.timeout) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        # Parse price data
                        if data:
                            return {
                                "yes_price": float(data.get("yes", 0.5)),
                                "no_price": float(data.get("no", 0.5))
                            }
        except Exception as e:
            print(f"Polymarket price API error: {e}")

        return None

    @staticmethod
    def parse_outcome_prices(market: Dict[str, Any]) -> Dict[str, float]:
        """
        Parse outcome prices from market data

        Args:
            market: Market dictionary from API

        Returns:
            Dict with yes_price and no_price
        """
        import json

        try:
            prices_str = market.get("outcomePrices", '["0.5", "0.5"]')
            if isinstance(prices_str, str):
                prices = json.loads(prices_str)
            else:
                prices = prices_str

            return {
                "yes_price": float(prices[0]) if len(prices) > 0 else 0.5,
                "no_price": float(prices[1]) if len(prices) > 1 else 0.5
            }
        except:
            return {"yes_price": 0.5, "no_price": 0.5}

    @staticmethod
    def format_volume(volume: float) -> str:
        """Format volume for display"""
        if volume >= 1_000_000:
            return f"${volume / 1_000_000:.1f}M"
        elif volume >= 1_000:
            return f"${volume / 1_000:.1f}K"
        return f"${volume:.0f}"
