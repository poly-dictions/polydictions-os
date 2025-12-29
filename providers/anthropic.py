"""
Anthropic Claude Provider
AI decision-making for prediction market analysis
https://anthropic.com
"""

import aiohttp
from typing import Optional, List, Dict, Any


class AnthropicProvider:
    """Anthropic Claude API client for AI analysis"""

    BASE_URL = "https://api.anthropic.com/v1/messages"
    DEFAULT_MODEL = "claude-3-haiku-20240307"

    def __init__(
        self,
        api_key: str,
        model: str = None,
        timeout: int = 60
    ):
        """
        Initialize Anthropic provider

        Args:
            api_key: Anthropic API key
            model: Model to use (default: claude-3-haiku-20240307)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.model = model or self.DEFAULT_MODEL
        self.timeout = timeout

    async def complete(
        self,
        prompt: str,
        system: str = None,
        max_tokens: int = 1024,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        Get completion from Claude

        Args:
            prompt: User prompt
            system: System prompt (optional)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            Generated text or None on failure
        """
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

        messages = [{"role": "user", "content": prompt}]

        data = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": messages
        }

        if system:
            data["system"] = system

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
                        text = result.get("content", [{}])[0].get("text", "")
                        return text.strip()
                    else:
                        error = await resp.text()
                        print(f"Claude API error: {resp.status} - {error}")
        except Exception as e:
            print(f"Claude error: {e}")

        return None

    async def analyze_market(
        self,
        question: str,
        facts: str,
        prompt_template: str = None
    ) -> Optional[str]:
        """
        Analyze a prediction market with research data

        Args:
            question: The market question
            facts: Research facts from FactsAI or other source
            prompt_template: Custom prompt template (optional)

        Returns:
            Analysis response or None on failure
        """
        if prompt_template:
            prompt = prompt_template.format(question=question, facts=facts)
        else:
            prompt = f"""You are a prediction markets analyst.

USER QUESTION: {question}

RESEARCH DATA:
{facts}

Analyze this market and provide:
1. Key facts (2-3 bullet points)
2. Your call: YES or NO
3. Brief reasoning

Keep response under 500 characters. Use lowercase."""

        return await self.complete(prompt, max_tokens=300)

    async def make_trading_decision(
        self,
        market_data: Dict[str, Any],
        research: str
    ) -> Dict[str, Any]:
        """
        Make a trading decision for a market

        Args:
            market_data: Market information (title, prices, volume, etc.)
            research: Research context

        Returns:
            Decision dict with action, confidence, reasoning
        """
        prompt = f"""Analyze this prediction market and decide whether to trade.

MARKET: {market_data.get('title', 'Unknown')}
CURRENT YES PRICE: {market_data.get('yes_price', 'N/A')}
CURRENT NO PRICE: {market_data.get('no_price', 'N/A')}
VOLUME: {market_data.get('volume', 'N/A')}

RESEARCH:
{research}

Respond in JSON format:
{{
    "action": "BUY_YES" | "BUY_NO" | "HOLD",
    "confidence": 0-100,
    "reasoning": "brief explanation"
}}"""

        response = await self.complete(prompt, max_tokens=200)

        if response:
            try:
                import json
                return json.loads(response)
            except:
                pass

        return {"action": "HOLD", "confidence": 0, "reasoning": "Failed to analyze"}
