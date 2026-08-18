# PolydictionsOS

Open-source prediction market agent framework. Build AI agents that analyze markets, respond to mentions, and provide trading insights.

## Features

- **Mention Agent** - X bot that responds to mentions with AI analysis
- **Analysis Agent** - Scans markets and finds trading opportunities
- **Modular Providers** - Easy to swap data sources and AI models
- **Customizable Prompts** - Tune agent behavior via prompt templates

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/polydictions/polydictions-os.git
cd polydictions-os
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Run

```bash
# Run the mention bot
python examples/run_mention_bot.py

# Run market analysis
python examples/run_analysis.py

# Find trading opportunities
python examples/run_analysis.py opportunities
```

## Architecture

```
polydictions-os/
├── providers/          # API integrations
│   ├── twitter.py      # X API v2
│   ├── factsai.py      # FactsAI research
│   ├── livetennis.py   # Live Tennis API research (tennis markets)
│   ├── anthropic.py    # Claude AI
│   └── polymarket.py   # Polymarket Gamma API
├── agents/             # Autonomous agents
│   ├── base.py         # Base agent class
│   ├── mention_agent.py    # X mention responder
│   └── analysis_agent.py   # Market analyzer
├── config/             # Configuration
│   ├── prompts.py      # AI prompt templates
│   └── settings.py     # Environment settings
└── examples/           # Usage examples
```

## Providers

### XProvider
X (Twitter) integration via [X API v2](https://developer.x.com)

```python
from providers import XProvider

x = XProvider(
    bearer_token="your_bearer_token",
    api_key="your_api_key",
    api_secret="your_api_secret",
    access_token="your_access_token",
    access_secret="your_access_secret"
)

# Get mentions
mentions = await x.get_mentions(user_id="123456")

# Post reply
await x.reply(tweet_id, "your response")

# Search tweets
tweets = await x.search_tweets("polymarket")
```

### FactsAIProvider
Research and fact-gathering via [FactsAI](https://factsai.org)

```python
from providers import FactsAIProvider

factsai = FactsAIProvider(api_key="your_key")

# Research a question
facts, raw = await factsai.research("Will Trump win 2028?")
```

### LiveTennisProvider
Structured tennis facts for tennis markets via the [Live Tennis API](https://livetennisapi.com) (contributed and maintained by the Live Tennis API team). A drop-in research provider that mirrors `FactsAIProvider`: given a market question, it detects a two-player matchup and returns rankings/Elo, head-to-head, and live score instead of a generic web-research pass.

```python
from providers import LiveTennisProvider

tennis = LiveTennisProvider(api_key="your_key")  # free key: https://livetennisapi.com/subscribe/free

# Same interface as FactsAIProvider
facts, raw = await tennis.research("Alcaraz vs Sinner")
# ...or key on the two players directly
facts, raw = await tennis.research_matchup("Alcaraz", "Sinner")
```

Returns `(None, None)` when the question is not a tennis matchup, so the agent falls back to `FactsAIProvider`. Player search, current ranking and live score are on the free keyed tier (30 req/min, 100/day — develop-and-test, not continuous fast polling); head-to-head requires a paid tier and is skipped gracefully otherwise. This is an optional research signal, not a settlement oracle — `polymarket.py` stays the market client.

### AnthropicProvider
AI analysis via [Claude](https://anthropic.com)

```python
from providers import AnthropicProvider

claude = AnthropicProvider(api_key="your_key")

# Get completion
response = await claude.complete("Analyze this market...")

# Make trading decision
decision = await claude.make_trading_decision(market_data, research)
```

### PolymarketProvider
Market data from [Polymarket](https://polymarket.com)

```python
from providers import PolymarketProvider

pm = PolymarketProvider()

# Get top markets
markets = await pm.get_markets(limit=100, order="volume")

# Search markets
results = await pm.search_markets("trump")

# Get event by slug
event = await pm.get_event_by_slug("presidential-election-2024")
```

## Agents

### MentionAgent

Monitors X mentions and responds with AI analysis.

**Pipeline:**
1. Check for new @mentions
2. Extract question from tweet
3. Research with FactsAI
4. Generate response with Claude
5. Post reply

```python
from agents import MentionAgent

agent = MentionAgent(
    x=x_client,
    factsai=factsai,
    anthropic=anthropic,
    username="polydagent"
)

# Run continuously
await agent.run(interval=30)
```

### AnalysisAgent

Analyzes prediction markets and finds opportunities.

```python
from agents import AnalysisAgent

agent = AnalysisAgent(
    polymarket=pm,
    factsai=factsai,
    anthropic=anthropic
)

# Analyze single market
result = await agent.analyze_market(market)

# Find opportunities
opportunities = await agent.find_opportunities(min_confidence=70)
```

## Customization

### Custom Prompts

Edit `config/prompts.py` to customize agent responses:

```python
MENTION_RESPONSE_PROMPT = """Your custom prompt here...

{question}
{facts}

..."""
```

### Custom Agent

Extend `BaseAgent` to create your own:

```python
from agents import BaseAgent

class MyAgent(BaseAgent):
    async def process(self, data):
        # Your logic here
        return result

    async def run_once(self):
        # Called each iteration
        return processed_count
```

## API Keys

| Service | Get Key |
|---------|---------|
| X API | https://developer.x.com |
| FactsAI | https://factsai.org |
| Live Tennis API (optional) | https://livetennisapi.com/subscribe/free |
| Anthropic | https://console.anthropic.com |

## License

MIT License - see [LICENSE](LICENSE)

## Links

- [Polydictions](https://polydictions.com)
- [Polymarket](https://polymarket.com)
- [X @polydagent](https://x.com/polydagent)

---

Built by [@polydictions](https://x.com/polydictions)
