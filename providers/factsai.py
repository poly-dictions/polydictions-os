"""
FactsAI Provider
Research and fact-gathering for prediction market analysis
https://factsai.org
"""

import aiohttp
import asyncio
from typing import Optional, Tuple, Dict, Any


class FactsAIProvider:
    """FactsAI API client for market research"""

    BASE_URL = "https://factsai.org/answer"

    def __init__(self, api_key: str, timeout: int = 120):
        """
        Initialize FactsAI provider

        Args:
            api_key: FactsAI API key (get from https://factsai.org)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout

    async def research(
        self,
        question: str,
        retries: int = 3
    ) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """
        Research a question using FactsAI

        Args:
            question: The question to research
            retries: Number of retry attempts

        Returns:
            Tuple of (answer_text, raw_response) or (None, None) on failure
        """
        query = f"Research this question thoroughly with current data and sources: {question}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {"query": query, "text": True}

        for attempt in range(retries):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self.BASE_URL,
                        headers=headers,
                        json=data,
                        timeout=self.timeout
                    ) as resp:
                        if resp.status == 200:
                            result = await resp.json()
                            if result.get("success") and result.get("data"):
                                answer = result["data"].get("answer", "") or result["data"].get("text", "")
                                if isinstance(answer, dict):
                                    answer = answer.get("text", str(answer))
                                return str(answer).strip(), result
                        elif resp.status == 429:
                            # Rate limited - exponential backoff
                            wait_time = (attempt + 1) * 10
                            print(f"FactsAI rate limited, waiting {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            continue
                        else:
                            print(f"FactsAI API error: {resp.status}")
            except asyncio.TimeoutError:
                print(f"FactsAI timeout (attempt {attempt + 1}/{retries})")
            except Exception as e:
                print(f"FactsAI error: {e}")

        return None, None

    async def get_market_context(self, market_question: str) -> Optional[str]:
        """
        Get research context for a specific market question

        Args:
            market_question: The prediction market question

        Returns:
            Research summary or None on failure
        """
        facts, _ = await self.research(market_question)
        return facts
