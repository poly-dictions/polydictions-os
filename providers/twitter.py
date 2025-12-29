"""
X (Twitter) Provider
X API v2 integration for social interactions
https://developer.x.com
"""

import aiohttp
from typing import Optional, List, Dict, Any


class XProvider:
    """X API v2 client for social integration"""

    BASE_URL = "https://api.x.com/2"

    def __init__(
        self,
        bearer_token: str,
        api_key: str = None,
        api_secret: str = None,
        access_token: str = None,
        access_secret: str = None,
        timeout: int = 60
    ):
        """
        Initialize X provider

        Args:
            bearer_token: X API Bearer token (for read operations)
            api_key: X API Key (for write operations)
            api_secret: X API Secret
            access_token: User access token
            access_secret: User access secret
            timeout: Request timeout in seconds
        """
        self.bearer_token = bearer_token
        self.api_key = api_key
        self.api_secret = api_secret
        self.access_token = access_token
        self.access_secret = access_secret
        self.timeout = timeout

    def _get_headers(self, auth_type: str = "bearer") -> Dict[str, str]:
        """Get authorization headers"""
        if auth_type == "bearer":
            return {
                "Authorization": f"Bearer {self.bearer_token}",
                "Content-Type": "application/json"
            }
        return {"Content-Type": "application/json"}

    async def get_mentions(
        self,
        user_id: str,
        since_id: str = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get mentions of a user

        Args:
            user_id: X user ID
            since_id: Return results after this tweet ID
            max_results: Maximum results (10-100)

        Returns:
            List of tweet dictionaries
        """
        url = f"{self.BASE_URL}/users/{user_id}/mentions"
        params = {
            "max_results": min(max_results, 100),
            "tweet.fields": "created_at,author_id,text,conversation_id",
            "expansions": "author_id",
            "user.fields": "username,name"
        }

        if since_id:
            params["since_id"] = since_id

        headers = self._get_headers("bearer")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("data", [])
                    else:
                        error = await resp.text()
                        print(f"X API error: {resp.status} - {error}")
        except Exception as e:
            print(f"X API error: {e}")

        return []

    async def post_tweet(
        self,
        text: str,
        reply_to: str = None
    ) -> Optional[str]:
        """
        Post a tweet

        Args:
            text: Tweet text
            reply_to: Tweet ID to reply to (optional)

        Returns:
            New tweet ID or None on failure
        """
        url = f"{self.BASE_URL}/tweets"

        headers = self._get_headers("oauth")

        data = {"text": text}

        if reply_to:
            data["reply"] = {"in_reply_to_tweet_id": reply_to}

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    url,
                    headers=headers,
                    json=data,
                    timeout=self.timeout
                ) as resp:
                    if resp.status in [200, 201]:
                        result = await resp.json()
                        return result.get("data", {}).get("id")
                    else:
                        error = await resp.text()
                        print(f"Tweet failed: {error}")
        except Exception as e:
            print(f"X post error: {e}")

        return None

    async def reply(
        self,
        tweet_id: str,
        text: str
    ) -> Optional[str]:
        """
        Reply to a tweet

        Args:
            tweet_id: Tweet ID to reply to
            text: Reply text

        Returns:
            New tweet ID or None on failure
        """
        return await self.post_tweet(text, reply_to=tweet_id)

    async def get_user_by_username(
        self,
        username: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get user info by username

        Args:
            username: X username (without @)

        Returns:
            User data or None
        """
        url = f"{self.BASE_URL}/users/by/username/{username}"
        params = {"user.fields": "id,name,username,description,public_metrics"}

        headers = self._get_headers("bearer")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("data")
        except Exception as e:
            print(f"X API error: {e}")

        return None

    async def get_user_tweets(
        self,
        user_id: str,
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get recent tweets from a user

        Args:
            user_id: X user ID
            max_results: Maximum tweets to fetch

        Returns:
            List of tweet dictionaries
        """
        url = f"{self.BASE_URL}/users/{user_id}/tweets"
        params = {
            "max_results": min(max_results, 100),
            "tweet.fields": "created_at,text,public_metrics"
        }

        headers = self._get_headers("bearer")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("data", [])
        except Exception as e:
            print(f"X API error: {e}")

        return []

    async def search_tweets(
        self,
        query: str,
        max_results: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Search recent tweets

        Args:
            query: Search query
            max_results: Maximum results

        Returns:
            List of matching tweets
        """
        url = f"{self.BASE_URL}/tweets/search/recent"
        params = {
            "query": query,
            "max_results": min(max_results, 100),
            "tweet.fields": "created_at,author_id,text",
            "expansions": "author_id"
        }

        headers = self._get_headers("bearer")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=self.timeout
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("data", [])
        except Exception as e:
            print(f"X search error: {e}")

        return []


# Alias for backwards compatibility
TwitterProvider = XProvider
