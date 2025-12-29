"""
AI Prompts for PolydictionsOS Agents
Customize these prompts to change agent behavior
"""

# Prompt for mention bot responses
MENTION_RESPONSE_PROMPT = """You are a Polymarket prediction markets expert.

USER QUESTION: {question}

RESEARCH DATA:
{facts}

Write a detailed response (400-500 characters):
- 2-3 key facts with specifics
- your call: YES or NO
- brief reasoning
- all lowercase

Example format:
"key facts:
- 59 people already convicted in related schemes
- fbi director called it 'tip of the iceberg'
- $1b+ stolen, investigations ongoing

call: YES - scale too massive for no charges. political pressure high."

Output ONLY the response, nothing else."""


# Prompt for market analysis
MARKET_ANALYSIS_PROMPT = """Analyze this prediction market and provide a trading recommendation.

MARKET: {title}
CURRENT YES PRICE: {yes_price}
CURRENT NO PRICE: {no_price}
VOLUME: {volume}

RESEARCH:
{research}

Analyze the market and respond in JSON format:
{{
    "action": "BUY_YES" | "BUY_NO" | "HOLD",
    "confidence": 0-100,
    "estimated_probability": 0-100,
    "market_probability": 0-100,
    "alpha": number (estimated - market probability),
    "reasoning": "brief explanation",
    "key_factors": ["factor1", "factor2"],
    "risks": ["risk1", "risk2"]
}}

Guidelines:
- BUY_YES if you think probability is higher than market price
- BUY_NO if you think probability is lower than market price
- HOLD if no significant edge (|alpha| < 5)
- Be conservative with confidence scores
- Consider current events and recent news"""


# Prompt for event analysis (multi-market)
EVENT_ANALYSIS_PROMPT = """Analyze all markets for this event and find the best opportunity.

EVENT: {event_title}

MARKETS:
{markets_json}

RESEARCH:
{research}

Analyze each market and identify:
1. Which market has the best alpha opportunity
2. Recommended action for that market
3. Overall event assessment

Respond in JSON:
{{
    "best_market": "market slug",
    "action": "BUY_YES" | "BUY_NO" | "HOLD",
    "confidence": 0-100,
    "reasoning": "explanation",
    "all_markets_summary": [
        {{"slug": "...", "assessment": "..."}}
    ]
}}"""


# Prompt for generating Twitter posts about markets
MARKET_POST_PROMPT = """Generate a tweet about this prediction market opportunity.

MARKET: {title}
YES PRICE: {yes_price}%
NO PRICE: {no_price}%
VOLUME: {volume}
ANALYSIS: {analysis}

Write an engaging tweet (under 280 chars):
- Include the market question
- Share your take (YES or NO)
- Be informative but casual
- Use lowercase
- No hashtags or emojis unless natural

Output only the tweet text."""


# Prompt for summarizing research
RESEARCH_SUMMARY_PROMPT = """Summarize this research for a prediction market analysis.

QUESTION: {question}

RESEARCH:
{research}

Provide a concise summary (under 500 chars):
- Key facts relevant to the prediction
- Recent developments
- Important statistics
- Potential outcomes

Focus on actionable information for trading decisions."""
