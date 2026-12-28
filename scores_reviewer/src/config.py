"""Settings that must stay out of the code, such as API keys."""

import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).parent.parent / ".env"


class ConfigError(Exception):
    """A required setting is missing."""


def get_balldontlie_key() -> str:
    """Return the API key from the environment or the .env file."""
    load_dotenv(ENV_FILE, encoding="utf-8-sig")
    key = os.environ.get("BALLDONTLIE_API_KEY", "").strip()
    if not key:
        raise ConfigError("BALLDONTLIE_API_KEY is missing. Add it to the .env file.")
    return key
