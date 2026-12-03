"""OpenAI-backed structured maintenance request triage."""

import html
import logging
import time

from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)
from pydantic import ValidationError
from tenacity import (
    RetryCallState,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import Settings, get_settings, setup_logging
from app.exceptions import (
    InvalidRequestError,
    LLMRefusalError,
    LLMServiceError,
)
from app.prompts.triage_prompts import (
    PROMPT_VERSION,
    TRIAGE_SYSTEM_PROMPT,
    build_triage_user_message,
)
from app.schemas import MaintenanceRequestAnalysis, MaintenanceRequestInput

logger = logging.getLogger(__name__)

_RETRYABLE_OPENAI_ERRORS = (
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
)


def _log_retry_attempt(retry_state: RetryCallState) -> None:
    exception = (
        retry_state.outcome.exception()
        if retry_state.outcome is not None
        else None
    )
    logger.warning(
        "Retrying OpenAI parse; retry_attempt=%s; error_type=%s",
        retry_state.attempt_number + 1,
        type(exception).__name__ if exception is not None else "unknown",
    )


@retry(
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(_RETRYABLE_OPENAI_ERRORS),
    before_sleep=_log_retry_attempt,
    reraise=True,
)
def _call_openai_parse(
    client: OpenAI,
    settings: Settings,
    user_message: str,
):
    """Call OpenAI Structured Outputs with a settings-bounded retry policy."""
    return client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": TRIAGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        response_format=MaintenanceRequestAnalysis,
        temperature=0,
    )


def analyze_maintenance_request(raw_text: str) -> MaintenanceRequestAnalysis:
    """Analyze an untrusted request and return validated structured fields."""
    try:
        request = MaintenanceRequestInput(raw_text=raw_text)
    except ValidationError as exc:
        raise InvalidRequestError(
            "Maintenance request must be non-empty text of no more than "
            "4,000 characters."
        ) from exc

    setup_logging()
    settings = get_settings()
    setup_logging(settings.log_level)
    user_message = build_triage_user_message(
        html.escape(request.raw_text, quote=True)
    )
    started_at = time.perf_counter()

    try:
        with OpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.request_timeout,
            max_retries=0,
        ) as client:
            response = _call_openai_parse.retry_with(
                stop=stop_after_attempt(settings.max_retries)
            )(client, settings, user_message)
    except OpenAIError as exc:
        latency_ms = (time.perf_counter() - started_at) * 1000
        logger.error(
            "Maintenance triage failed; prompt_version=%s; model=%s; "
            "latency_ms=%.2f; tokens=unavailable; error_type=%s",
            PROMPT_VERSION,
            settings.openai_model,
            latency_ms,
            type(exc).__name__,
        )
        raise LLMServiceError(
            "The maintenance request could not be analyzed by the OpenAI "
            "service."
        ) from exc

    latency_ms = (time.perf_counter() - started_at) * 1000
    usage = response.usage
    prompt_tokens = usage.prompt_tokens if usage is not None else None
    completion_tokens = usage.completion_tokens if usage is not None else None
    total_tokens = usage.total_tokens if usage is not None else None

    if not response.choices:
        raise LLMRefusalError("The model returned no parsed maintenance analysis.")
    message = response.choices[0].message
    if message.refusal:
        logger.warning(
            "Maintenance triage refused; prompt_version=%s; model=%s; "
            "latency_ms=%.2f; tokens=(prompt:%s,completion:%s,total:%s)",
            PROMPT_VERSION,
            settings.openai_model,
            latency_ms,
            prompt_tokens,
            completion_tokens,
            total_tokens,
        )
        raise LLMRefusalError(
            "The model refused to analyze this maintenance request."
        )

    if message.parsed is None:
        raise LLMRefusalError("The model returned no parsed maintenance analysis.")

    analysis = message.parsed
    logger.info(
        "Maintenance triage completed; prompt_version=%s; model=%s; "
        "latency_ms=%.2f; tokens=(prompt:%s,completion:%s,total:%s); "
        "category=%s; needs_clarification=%s",
        PROMPT_VERSION,
        settings.openai_model,
        latency_ms,
        prompt_tokens,
        completion_tokens,
        total_tokens,
        analysis.category,
        analysis.needs_clarification,
    )
    return analysis
