"""
PolydictionsOS Providers
API integrations for market data, research, and AI
"""

from .factsai import FactsAIProvider
from .livetennis import LiveTennisProvider
from .anthropic import AnthropicProvider
from .polymarket import PolymarketProvider
from .twitter import XProvider, TwitterProvider

__all__ = [
    "FactsAIProvider",
    "LiveTennisProvider",
    "AnthropicProvider",
    "PolymarketProvider",
    "XProvider",
    "TwitterProvider"  # Alias for backwards compatibility
]
