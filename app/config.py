"""Environment-backed settings and application logging configuration."""

import logging
import math
import os
from dataclasses import dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

from app.exceptions import ConfigurationError

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
_PLACEHOLDER_API_KEY_PREFIXES = (
    "your_",
    "your-",
    "replace",
    "placeholder",
    "change_me",
    "change-me",
    "insert_",
    "<",
)
_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_LOG_FILE_PATH = Path(__file__).resolve().parents[1] / "logs" / "reiq.log"
_LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_HANDLER_MARKER = "_reiq_handler_kind"


@dataclass(frozen=True)
class Settings:
    """Validated application settings."""

    openai_api_key: str
    openai_model: str = DEFAULT_OPENAI_MODEL
    max_retries: int = 3
    request_timeout: float = 30.0
    log_level: str = "INFO"


def get_settings() -> Settings:
    """Load and validate settings from the environment and project .env."""
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key.casefold().startswith(_PLACEHOLDER_API_KEY_PREFIXES):
        raise ConfigurationError(
            "OPENAI_API_KEY is missing or still contains placeholder text. "
            "Set a valid key in the project .env file."
        )

    model = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip()
    if not model:
        raise ConfigurationError("OPENAI_MODEL cannot be empty.")

    try:
        max_retries = int(os.getenv("OPENAI_MAX_RETRIES", "3"))
    except ValueError as exc:
        raise ConfigurationError(
            "OPENAI_MAX_RETRIES must be a non-negative integer."
        ) from exc
    if max_retries < 0:
        raise ConfigurationError(
            "OPENAI_MAX_RETRIES must be a non-negative integer."
        )

    try:
        request_timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30.0"))
    except ValueError as exc:
        raise ConfigurationError(
            "OPENAI_TIMEOUT_SECONDS must be a positive number."
        ) from exc
    if not math.isfinite(request_timeout) or request_timeout <= 0:
        raise ConfigurationError(
            "OPENAI_TIMEOUT_SECONDS must be a positive finite number."
        )

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in _ALLOWED_LOG_LEVELS:
        raise ConfigurationError(
            "LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL."
        )

    return Settings(
        openai_api_key=api_key,
        openai_model=model,
        max_retries=max_retries,
        request_timeout=request_timeout,
        log_level=log_level,
    )


def setup_logging(log_level: str | None = None) -> None:
    """Configure idempotent console and rotating-file logging handlers."""
    load_dotenv()
    selected_level = (
        log_level if log_level is not None else os.getenv("LOG_LEVEL", "INFO")
    ).strip().upper()
    numeric_level = logging.getLevelNamesMapping().get(selected_level)
    if selected_level not in _ALLOWED_LOG_LEVELS or numeric_level is None:
        raise ConfigurationError(
            "LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL."
        )

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    formatter = logging.Formatter(_LOG_FORMAT)
    handlers = {
        getattr(handler, _HANDLER_MARKER): handler
        for handler in root_logger.handlers
        if getattr(handler, _HANDLER_MARKER, None) in {"console", "file"}
    }

    if "console" not in handlers:
        console_handler = logging.StreamHandler()
        setattr(console_handler, _HANDLER_MARKER, "console")
        root_logger.addHandler(console_handler)
        handlers["console"] = console_handler

    if "file" not in handlers:
        _LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            _LOG_FILE_PATH,
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        setattr(file_handler, _HANDLER_MARKER, "file")
        root_logger.addHandler(file_handler)
        handlers["file"] = file_handler

    for handler in handlers.values():
        handler.setLevel(numeric_level)
        handler.setFormatter(formatter)
