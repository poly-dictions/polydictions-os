#!/usr/bin/env python3
"""
Example: Run Market Analysis

This script demonstrates how to analyze prediction markets
and find trading opportunities.

Usage:
    python examples/run_analysis.py

Requirements:
    - Copy .env.example to .env and fill in API keys
    - pip install aiohttp
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from providers import (
    PolymarketProvider,
    FactsAIProvider,
    LiveTennisProvider,
    AnthropicProvider,
)
from agents import AnalysisAgent
from config import Settings


async def main():
    print("=" * 50)
    print("POLYDICTIONS MARKET ANALYZER")
    print("=" * 50)

    # Load settings from .env
    try:
        settings = Settings.from_env()
    except KeyError as e:
        print(f"Missing required environment variable: {e}")
        print("Copy .env.example to .env and fill in your API keys")
        return

    # Initialize providers
    polymarket = PolymarketProvider()
    factsai = FactsAIProvider(api_key=settings.factsai_api_key)
    anthropic = AnthropicProvider(
        api_key=settings.anthropic_api_key,
        model=settings.anthropic_model
    )

    # Optional: Live Tennis API research provider (tennis markets only).
    # When a market question is a tennis matchup, this supplies structured
    # facts (rankings/Elo, head-to-head, live score) instead of a generic
    # web-research pass. Enabled only when LIVETENNIS_API_KEY is set.
    livetennis = (
        LiveTennisProvider(api_key=settings.livetennis_api_key)
        if settings.livetennis_api_key
        else None
    )

    # Create agent
    agent = AnalysisAgent(
        polymarket=polymarket,
        factsai=factsai,
        anthropic=anthropic
    )

    print("Fetching top markets...")

    # Get top markets by volume
    markets = await polymarket.get_markets(limit=10, order="volume")

    if not markets:
        print("Failed to fetch markets")
        return

    print(f"Found {len(markets)} markets\n")

    # Analyze each market
    for i, market in enumerate(markets[:5], 1):
        title = market.get("question", "Unknown")
        prices = polymarket.parse_outcome_prices(market)
        volume = polymarket.format_volume(float(market.get("volume", 0)))

        print(f"\n{'='*50}")
        print(f"Market {i}: {title[:60]}...")
        print(f"YES: {prices['yes_price']*100:.0f}% | NO: {prices['no_price']*100:.0f}%")
        print(f"Volume: {volume}")
        print("-" * 50)

        # For tennis markets, prefer structured Live Tennis facts as the
        # research context; fall back to the default (FactsAI) otherwise.
        research = None
        if livetennis:
            research = await livetennis.get_market_context(title)
            if research:
                print("Using Live Tennis API research for this market")

        # Analyze (research=None lets the agent fetch its default research)
        result = await agent.analyze_market(market, research=research)

        if result.get("error"):
            print(f"Error: {result['error']}")
            continue

        print(f"Action: {result.get('action', 'HOLD')}")
        print(f"Confidence: {result.get('confidence', 0)}%")
        print(f"Reasoning: {result.get('reasoning', 'N/A')[:200]}...")

    print("\n" + "=" * 50)
    print("Analysis complete!")


async def find_opportunities():
    """Find high-confidence trading opportunities"""
    print("=" * 50)
    print("FINDING OPPORTUNITIES")
    print("=" * 50)

    settings = Settings.from_env()

    polymarket = PolymarketProvider()
    factsai = FactsAIProvider(api_key=settings.factsai_api_key)
    anthropic = AnthropicProvider(api_key=settings.anthropic_api_key)

    agent = AnalysisAgent(
        polymarket=polymarket,
        factsai=factsai,
        anthropic=anthropic
    )

    opportunities = await agent.find_opportunities(
        min_confidence=70,
        limit=20
    )

    if not opportunities:
        print("No high-confidence opportunities found")
        return

    print(f"\nFound {len(opportunities)} opportunities:\n")

    for opp in opportunities:
        print(f"- {opp.get('market', 'Unknown')[:50]}...")
        print(f"  Action: {opp.get('action')} | Confidence: {opp.get('confidence')}%")
        print()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "opportunities":
        asyncio.run(find_opportunities())
    else:
        asyncio.run(main())
