#!/usr/bin/env python3
"""
Example: Run the Mention Bot

This script demonstrates how to run the mention bot
that responds to Twitter mentions with AI analysis.

Usage:
    python examples/run_mention_bot.py

Requirements:
    - Copy .env.example to .env and fill in API keys
    - pip install aiohttp
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from providers import TwitterProvider, FactsAIProvider, AnthropicProvider
from agents import MentionAgent
from config import Settings


async def main():
    print("=" * 50)
    print("POLYDICTIONS MENTION BOT")
    print("=" * 50)

    # Load settings from .env
    try:
        settings = Settings.from_env()
    except KeyError as e:
        print(f"Missing required environment variable: {e}")
        print("Copy .env.example to .env and fill in your API keys")
        return

    if not settings.validate():
        print("Invalid settings. Check your API keys.")
        return

    print(f"Bot username: @{settings.twitter_username}")
    print(f"Check interval: {settings.check_interval}s")

    # Initialize providers
    twitter = TwitterProvider(
        api_key=settings.twitter_api_key,
        login_cookie=settings.twitter_login_cookie,
        proxy=settings.twitter_proxy
    )

    factsai = FactsAIProvider(api_key=settings.factsai_api_key)

    anthropic = AnthropicProvider(
        api_key=settings.anthropic_api_key,
        model=settings.anthropic_model
    )

    # Create agent
    agent = MentionAgent(
        twitter=twitter,
        factsai=factsai,
        anthropic=anthropic,
        username=settings.twitter_username
    )

    print("Starting bot...")
    print("Press Ctrl+C to stop")
    print("=" * 50)

    # Run the agent
    try:
        await agent.run(interval=settings.check_interval)
    except KeyboardInterrupt:
        print("\nStopping bot...")
        agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
