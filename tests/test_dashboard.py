from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from app.exceptions import (
    ConfigurationError,
    InvalidRequestError,
    LLMRefusalError,
    LLMServiceError,
)
from app.services import triage_analyzer

DASHBOARD_PATH = Path(__file__).resolve().parents[1] / "frontend" / "dashboard.py"


def test_dashboard_renders_system_telemetry_status():
    app = AppTest.from_file(str(DASHBOARD_PATH)).run()

    assert not app.exception
    assert any(
        element.label == "System & Telemetry Status"
        for element in app.expander
    )
    assert any(
        element.value == "PROMPT_VERSION: v1.1.0"
        for element in app.text
    )


@pytest.mark.parametrize(
    ("error_type", "expected_message"),
    [
        (
            InvalidRequestError,
            "Enter a valid maintenance request containing no more than "
            "4,000 characters.",
        ),
        (
            ConfigurationError,
            "AI analysis is not configured. Set a valid OPENAI_API_KEY "
            "in the project .env file.",
        ),
        (
            LLMRefusalError,
            "The AI model could not provide an analysis for this request. "
            "Review the request and try again.",
        ),
        (
            LLMServiceError,
            "The AI analysis service is temporarily unavailable. "
            "Please try again later.",
        ),
    ],
)
def test_dashboard_shows_specific_domain_error(
    monkeypatch, error_type, expected_message
):
    monkeypatch.setattr(
        triage_analyzer,
        "analyze_maintenance_request",
        Mock(side_effect=error_type("sensitive exception details")),
    )
    app = AppTest.from_file(str(DASHBOARD_PATH)).run()
    app.text_area[0].set_value("A maintenance issue needs attention.")
    submit_button = next(
        button
        for button in app.button
        if button.label == "Analyze Maintenance Request"
    )
    submit_button.click()
    app.run()

    displayed_errors = [element.value for element in app.error]
    assert expected_message in displayed_errors
    assert all(
        "sensitive exception details" not in message
        for message in displayed_errors
    )
