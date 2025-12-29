"""
PolydictionsOS Providers
API integrations for market data, research, and AI
"""

from .factsai import FactsAIProvider
from .anthropic import AnthropicProvider
from .polymarket import PolymarketProvider
from .twitter import XProvider, TwitterProvider

__all__ = [
    "FactsAIProvider",
    "AnthropicProvider",
    "PolymarketProvider",
    "XProvider",
    "TwitterProvider"  # Alias for backwards compatibility
]
