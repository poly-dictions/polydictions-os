"""
Base Agent
Foundation class for all PolydictionsOS agents
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from datetime import datetime


class BaseAgent(ABC):
    """Base class for all agents"""

    def __init__(self, name: str = "BaseAgent"):
        """
        Initialize agent

        Args:
            name: Agent name for logging
        """
        self.name = name
        self.running = False
        self.stats = {
            "started_at": None,
            "processed": 0,
            "errors": 0
        }

    def log(self, message: str, level: str = "INFO"):
        """Log a message with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{self.name}] [{level}] {message}", flush=True)

    @abstractmethod
    async def process(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Process a single item

        Args:
            data: Input data to process

        Returns:
            Result dict or None
        """
        pass

    async def run_once(self) -> int:
        """
        Run one iteration of the agent

        Returns:
            Number of items processed
        """
        return 0

    async def run(self, interval: int = 30):
        """
        Run the agent in a loop

        Args:
            interval: Seconds between iterations
        """
        self.running = True
        self.stats["started_at"] = datetime.now().isoformat()

        self.log(f"Starting agent loop (interval: {interval}s)")

        while self.running:
            try:
                processed = await self.run_once()
                self.stats["processed"] += processed

                if processed > 0:
                    self.log(f"Processed {processed} items")

            except Exception as e:
                self.stats["errors"] += 1
                self.log(f"Error: {e}", "ERROR")

            await asyncio.sleep(interval)

    def stop(self):
        """Stop the agent loop"""
        self.running = False
        self.log("Stopping agent")

    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics"""
        return {
            "name": self.name,
            "running": self.running,
            **self.stats
        }
