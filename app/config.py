"""Environment-backed configuration for the RE-IQ application."""

import logging
import os

from dotenv import load_dotenv

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
_PLACEHOLDER_API_KEYS = {
    "replace_with_your_api_key",
    "your_openai_api_key",
    "your-api-key-here",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def load_openai_model() -> str:
    """Load dotenv settings and validate OpenAI configuration."""
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if (
        not api_key
        or not api_key.startswith("sk-")
        or api_key.casefold() in _PLACEHOLDER_API_KEYS
    ):
        raise ValueError(
            "OPENAI_API_KEY is missing or invalid. Set it to a valid OpenAI "
            "API key in the project .env file."
        )

    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip()
    if not model:
        raise ValueError(
            "OPENAI_MODEL cannot be empty. Set it in the project .env file "
            "or remove it to use the default model."
        )
    return model
