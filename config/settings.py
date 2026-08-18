"""
Settings and Environment Configuration
Load settings from environment variables or .env file
"""

import os
from dataclasses import dataclass
from typing import Optional
from pathlib import Path


def load_dotenv(env_file: str = ".env"):
    """Load environment variables from .env file"""
    env_path = Path(env_file)
    if not env_path.exists():
        return

    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)


@dataclass
class Settings:
    """Application settings loaded from environment"""

    # Required credentials (must precede any defaulted field on a dataclass)
    x_bearer_token: str
    factsai_api_key: str
    anthropic_api_key: str

    # X API (optional)
    x_api_key: Optional[str] = None
    x_api_secret: Optional[str] = None
    x_access_token: Optional[str] = None
    x_access_secret: Optional[str] = None
    x_username: str = "polydagent"

    # Live Tennis API (optional — enables the tennis research provider)
    livetennis_api_key: Optional[str] = None

    # Anthropic
    anthropic_model: str = "claude-3-haiku-20240307"

    # Agent settings
    check_interval: int = 30
    state_dir: str = "./state"

    @classmethod
    def from_env(cls, env_file: str = ".env") -> "Settings":
        """
        Load settings from environment variables

        Args:
            env_file: Path to .env file

        Returns:
            Settings instance
        """
        load_dotenv(env_file)

        return cls(
            # X API
            x_bearer_token=os.environ["X_BEARER_TOKEN"],
            x_api_key=os.environ.get("X_API_KEY"),
            x_api_secret=os.environ.get("X_API_SECRET"),
            x_access_token=os.environ.get("X_ACCESS_TOKEN"),
            x_access_secret=os.environ.get("X_ACCESS_SECRET"),
            x_username=os.environ.get("X_USERNAME", "polydagent"),

            # FactsAI
            factsai_api_key=os.environ["FACTSAI_API_KEY"],

            # Live Tennis API (optional)
            livetennis_api_key=os.environ.get("LIVETENNIS_API_KEY"),

            # Anthropic
            anthropic_api_key=os.environ["ANTHROPIC_API_KEY"],
            anthropic_model=os.environ.get(
                "ANTHROPIC_MODEL",
                "claude-3-haiku-20240307"
            ),

            # Agent settings
            check_interval=int(os.environ.get("CHECK_INTERVAL", "30")),
            state_dir=os.environ.get("STATE_DIR", "./state")
        )

    def validate(self) -> bool:
        """Validate required settings are present"""
        required = [
            self.x_bearer_token,
            self.factsai_api_key,
            self.anthropic_api_key
        ]
        return all(required)
