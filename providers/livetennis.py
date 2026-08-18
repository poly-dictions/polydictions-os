"""
Live Tennis Provider
Research and fact-gathering for tennis prediction markets

Disclosure: this provider is contributed and maintained by the Live Tennis API
team (https://livetennisapi.com). It is one more research/facts data source
alongside factsai.py — NOT a market/venue and NOT an executor. polymarket.py
stays the market client; this module only supplies structured tennis facts
(head-to-head record, current rankings/Elo, live score) keyed on the two
players named in a market question.

Tiers (verified on prod): player search + current ranking + live score are on
the FREE keyed tier (30 req/min, 100/day: develop-and-test, not continuous fast
polling). Head-to-head requires BASIC; the model win-probability field requires
ULTRA. This provider degrades gracefully — a facts block is still returned from
the free fields when the paid ones are gated. Free key:
https://livetennisapi.com/subscribe/free
"""

import re
import aiohttp
import asyncio
from typing import Optional, Tuple, Dict, Any, List


class LiveTennisProvider:
    """Live Tennis API client for tennis-market research."""

    BASE_URL = "https://api.livetennisapi.com/api/public/v1"

    def __init__(self, api_key: str, timeout: int = 30):
        """
        Initialize Live Tennis provider

        Args:
            api_key: Live Tennis API key (free key from
                https://livetennisapi.com/subscribe/free)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout

    # ------------------------------------------------------------------ #
    # Provider interface (mirrors FactsAIProvider)
    # ------------------------------------------------------------------ #
    async def research(
        self,
        question: str,
        retries: int = 3
    ) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """
        Research a tennis market question.

        Detects a two-player matchup in the question, resolves both players,
        and assembles a facts block (rankings/Elo, head-to-head, live score).
        Returns (None, None) when the question is not a recognizable tennis
        matchup, so the caller can fall back to a generic research provider.

        Args:
            question: The prediction market question
            retries: Number of retry attempts per API call

        Returns:
            Tuple of (facts_text, raw_response) or (None, None) on no-match/failure
        """
        players = self.extract_players(question)
        if not players:
            return None, None

        p1_name, p2_name = players
        return await self.research_matchup(p1_name, p2_name, retries=retries)

    async def get_market_context(self, market_question: str) -> Optional[str]:
        """
        Get research context for a specific tennis market question.

        Args:
            market_question: The prediction market question

        Returns:
            Research summary or None when not a tennis matchup / on failure
        """
        facts, _ = await self.research(market_question)
        return facts

    # ------------------------------------------------------------------ #
    # Tennis-specific research (keyed on the two players)
    # ------------------------------------------------------------------ #
    async def research_matchup(
        self,
        player1: str,
        player2: str,
        retries: int = 3
    ) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        """
        Assemble tennis facts for a named matchup.

        Args:
            player1: First player name (or fragment, min 3 chars)
            player2: Second player name (or fragment, min 3 chars)
            retries: Number of retry attempts per API call

        Returns:
            Tuple of (facts_text, raw_response) or (None, None) on failure
        """
        raw: Dict[str, Any] = {"player1_query": player1, "player2_query": player2}

        # FREE: resolve each player (ranking/Elo live on the player object)
        p1 = await self._search_player(player1, retries=retries)
        p2 = await self._search_player(player2, retries=retries)
        raw["player1"] = p1
        raw["player2"] = p2

        if not p1 and not p2:
            return None, None

        # BASIC: head-to-head record keyed on the two names (gated -> None)
        h2h = await self._head_to_head(player1, player2, retries=retries)
        raw["h2h"] = h2h

        # FREE: live score, if either player is currently on court
        live = await self._live_score(p1, p2, retries=retries)
        raw["live"] = live

        facts = self._format_facts(player1, player2, p1, p2, h2h, live)
        return facts, raw

    # ------------------------------------------------------------------ #
    # Low-level API calls (all endpoints from the public OpenAPI spec)
    # ------------------------------------------------------------------ #
    async def _get(
        self,
        path: str,
        params: Dict[str, Any],
        retries: int
    ) -> Tuple[Optional[int], Optional[Any]]:
        """GET a path, returning (status, json) with retry/backoff on 429."""
        headers = {"X-API-Key": self.api_key, "Accept": "application/json"}

        for attempt in range(retries):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{self.BASE_URL}{path}",
                        headers=headers,
                        params=params,
                        timeout=self.timeout
                    ) as resp:
                        if resp.status == 200:
                            return resp.status, await resp.json()
                        if resp.status == 429:
                            # Free tier: 30 req/min, 100/day. Back off.
                            wait_time = (attempt + 1) * 10
                            print(f"Live Tennis rate limited, waiting {wait_time}s...")
                            await asyncio.sleep(wait_time)
                            continue
                        # 401 (bad key) / 403 (tier gate) / 404: report + stop
                        print(f"Live Tennis API {path} -> {resp.status}")
                        return resp.status, None
            except asyncio.TimeoutError:
                print(f"Live Tennis timeout (attempt {attempt + 1}/{retries})")
            except Exception as e:
                print(f"Live Tennis error: {e}")

        return None, None

    async def _search_player(
        self,
        name: str,
        retries: int
    ) -> Optional[Dict[str, Any]]:
        """FREE GET /players?search= -> the top-ranked match, or None."""
        _, data = await self._get("/players", {"search": name, "limit": 5}, retries)
        rows = data.get("data", []) if isinstance(data, dict) else []
        return rows[0] if rows else None

    async def _head_to_head(
        self,
        p1: str,
        p2: str,
        retries: int
    ) -> Optional[Dict[str, Any]]:
        """BASIC GET /h2h?p1=&p2= -> record dict, or None if gated/unavailable."""
        # min 3 chars each per the spec; skip the call if too short
        if len(p1.strip()) < 3 or len(p2.strip()) < 3:
            return None
        _, data = await self._get("/h2h", {"p1": p1, "p2": p2}, retries)
        return data if isinstance(data, dict) else None

    async def _live_score(
        self,
        p1: Optional[Dict[str, Any]],
        p2: Optional[Dict[str, Any]],
        retries: int
    ) -> Optional[Dict[str, Any]]:
        """FREE GET /matches?status=live&player= -> the current match, or None."""
        name = None
        for player in (p1, p2):
            if player and player.get("name"):
                name = player["name"]
                break
        if not name:
            return None
        _, data = await self._get(
            "/matches", {"status": "live", "player": name, "limit": 5}, retries
        )
        rows = data.get("data", []) if isinstance(data, dict) else []
        return rows[0] if rows else None

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def extract_players(question: str) -> Optional[Tuple[str, str]]:
        """
        Pull a two-player matchup out of a market question.

        Handles the common phrasings prediction markets use, e.g.
        "Alcaraz vs. Sinner", "Will Sinner beat Alcaraz?",
        "Djokovic - Medvedev". Returns (name1, name2) or None.
        """
        if not question:
            return None
        text = question.strip().rstrip("?").strip()

        patterns = [
            r"(.+?)\s+vs\.?\s+(.+)",
            r"(.+?)\s+v\.?\s+(.+)",
            r"(.+?)\s+(?:to\s+)?beats?\s+(.+)",
            r"(.+?)\s+[-–—]\s+(.+)",
        ]
        for pat in patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if not m:
                continue
            a = LiveTennisProvider._clean_name(m.group(1))
            b = LiveTennisProvider._clean_name(m.group(2))
            if len(a) >= 3 and len(b) >= 3:
                return a, b
        return None

    @staticmethod
    def _clean_name(fragment: str) -> str:
        """Strip common question scaffolding down to a player name fragment."""
        frag = fragment.strip()
        # drop a leading "Will "
        frag = re.sub(r"^will\s+", "", frag, flags=re.IGNORECASE)
        # cut trailing qualifiers ("... win the match", "... in 3 sets")
        frag = re.split(
            r"\s+(?:win|to\s+win|advance|reach|in\s+\d|at\s+the|during)\b",
            frag,
            flags=re.IGNORECASE,
        )[0]
        return frag.strip(" ,.–—-")

    @staticmethod
    def _rank_str(player: Optional[Dict[str, Any]], query: str) -> str:
        if not player:
            return f"{query}: not found in the roster"
        name = player.get("name", query)
        rank = player.get("ranking")
        pts = player.get("ranking_points")
        country = player.get("country")
        bits: List[str] = [name]
        if country:
            bits.append(f"({country})")
        if rank:
            rank_bit = f"rank #{rank}"
            if pts:
                rank_bit += f", {pts} pts"
            bits.append(rank_bit)
        else:
            bits.append("unranked/outside the tracked roster")
        return " ".join(bits)

    def _format_facts(
        self,
        q1: str,
        q2: str,
        p1: Optional[Dict[str, Any]],
        p2: Optional[Dict[str, Any]],
        h2h: Optional[Dict[str, Any]],
        live: Optional[Dict[str, Any]],
    ) -> str:
        lines: List[str] = ["Tennis facts (source: Live Tennis API):"]
        lines.append(f"- Player 1: {self._rank_str(p1, q1)}")
        lines.append(f"- Player 2: {self._rank_str(p2, q2)}")

        if isinstance(h2h, dict) and isinstance(h2h.get("totals"), dict):
            t = h2h["totals"]
            names = h2h.get("players") or {}
            n1 = (names.get("p1") or {}).get("name", q1)
            n2 = (names.get("p2") or {}).get("name", q2)
            lines.append(
                f"- Head-to-head: {n1} {t.get('p1_wins', 0)}-"
                f"{t.get('p2_wins', 0)} {n2} "
                f"({t.get('meetings', 0)} decided meetings)"
            )
        else:
            lines.append("- Head-to-head: unavailable (requires a BASIC key)")

        if isinstance(live, dict):
            score = live.get("score")
            lines.append(f"- Live now: yes{f' (score: {score})' if score else ''}")
        else:
            lines.append("- Live now: neither player currently on court")

        lines.append(
            "Note: rankings/Elo and head-to-head are historical/current-form "
            "signals, not a settlement oracle. The market resolves on the "
            "venue; this is optional research context only."
        )
        return "\n".join(lines)
