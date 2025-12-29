"""
Mention Agent
Monitors Twitter mentions and responds with AI analysis
"""

import asyncio
import re
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any, Set

from .base import BaseAgent
from ..providers import TwitterProvider, FactsAIProvider, AnthropicProvider
from ..config.prompts import MENTION_RESPONSE_PROMPT


class MentionAgent(BaseAgent):
    """
    Twitter mention bot that responds to questions with AI analysis

    Pipeline:
    1. Monitor mentions of @username
    2. Extract question from tweet
    3. Research with FactsAI
    4. Generate response with Claude
    5. Post reply
    """

    def __init__(
        self,
        twitter: TwitterProvider,
        factsai: FactsAIProvider,
        anthropic: AnthropicProvider,
        username: str,
        state_file: str = "answered_mentions.json"
    ):
        """
        Initialize mention agent

        Args:
            twitter: Twitter provider instance
            factsai: FactsAI provider instance
            anthropic: Anthropic provider instance
            username: Bot's Twitter username (without @)
            state_file: File to persist answered mentions
        """
        super().__init__(name="MentionAgent")

        self.twitter = twitter
        self.factsai = factsai
        self.anthropic = anthropic
        self.username = username.lower()

        self.state_file = Path(state_file)
        self.answered: Set[str] = self._load_state()
        self.start_time = int(time.time())

    def _load_state(self) -> Set[str]:
        """Load answered mentions from file"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    return set(json.load(f))
            except:
                pass
        return set()

    def _save_state(self):
        """Save answered mentions to file"""
        with open(self.state_file, 'w') as f:
            json.dump(list(self.answered), f)

    def _extract_question(self, text: str) -> Optional[str]:
        """Extract question from tweet text (remove @mentions)"""
        # Remove all @mentions
        question = re.sub(r'@\w+\s*', '', text).strip()

        # Must have some content
        if not question or len(question) < 5:
            return None

        return question

    async def analyze(self, question: str) -> Optional[str]:
        """
        Full analysis pipeline: FactsAI -> Claude

        Args:
            question: Question to analyze

        Returns:
            Response text or None
        """
        self.log(f"Analyzing: {question[:50]}...")

        # Step 1: Get facts from FactsAI
        self.log("Step 1: Calling FactsAI...")
        facts, _ = await self.factsai.research(question)

        if not facts:
            self.log("FactsAI failed", "ERROR")
            return None

        self.log(f"Got {len(facts)} chars of research")

        # Step 2: Get decision from Claude
        self.log("Step 2: Calling Claude...")

        prompt = MENTION_RESPONSE_PROMPT.format(
            question=question,
            facts=facts
        )

        response = await self.anthropic.complete(prompt, max_tokens=300)

        if not response:
            self.log("Claude failed", "ERROR")
            return None

        # Clean up response
        response = response.lower().strip()

        # Remove common AI prefixes
        for prefix in ["here is the response:", "here's the response:", "response:"]:
            if response.startswith(prefix):
                response = response[len(prefix):].strip()

        # Truncate if too long
        if len(response) > 500:
            response = response[:497] + "..."

        self.log(f"Generated response: {len(response)} chars")
        return response

    async def process(self, tweet: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Process a single mention

        Args:
            tweet: Tweet data from Twitter API

        Returns:
            Result dict or None
        """
        tweet_id = tweet.get("id")
        text = tweet.get("text", "")
        author = tweet.get("author", {})
        author_username = author.get("userName", "")

        # Skip if already answered
        if tweet_id in self.answered:
            return None

        # Skip own tweets
        if author_username.lower() == self.username:
            return None

        # Must explicitly mention us
        if f"@{self.username}" not in text.lower():
            return None

        # Extract question
        question = self._extract_question(text)
        if not question:
            self.log(f"No valid question in tweet {tweet_id}")
            return None

        self.log(f"New mention from @{author_username}: {question[:50]}...")

        # Analyze and generate response
        response = await self.analyze(question)

        if not response:
            return None

        # Post reply
        self.log("Posting reply...")
        new_tweet_id = await self.twitter.reply(tweet_id, response, is_long=True)

        if new_tweet_id:
            self.log(f"Posted reply: {new_tweet_id}")
            self.answered.add(tweet_id)
            self._save_state()

            return {
                "tweet_id": tweet_id,
                "reply_id": new_tweet_id,
                "question": question,
                "response": response
            }
        else:
            self.log("Failed to post reply", "ERROR")
            return None

    async def run_once(self) -> int:
        """Check for new mentions and process them"""
        self.log("Checking for new mentions...")

        # Get mentions since last check
        mentions = await self.twitter.get_mentions(
            self.username,
            since_time=self.start_time
        )

        # Filter to only those with @username in text
        real_mentions = [
            m for m in mentions
            if f"@{self.username}" in m.get("text", "").lower()
        ]

        self.log(f"Found {len(mentions)} total, {len(real_mentions)} with @{self.username}")

        processed = 0
        for mention in real_mentions:
            try:
                result = await self.process(mention)
                if result:
                    processed += 1
            except Exception as e:
                self.log(f"Error processing mention: {e}", "ERROR")

        # Update start time for next iteration
        self.start_time = int(time.time())

        return processed
