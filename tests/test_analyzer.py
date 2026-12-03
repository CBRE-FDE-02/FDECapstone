from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from pydantic import ValidationError

from app.config import load_openai_model
from app.schemas import MaintenanceRequestAnalysis
from app.services.triage_analyzer import analyze_maintenance_request

MERIDIAN_TICKET = (
    "The central air conditioning system on the seventh floor of Meridian "
    "Business Park has stopped working. Approximately 120 employees are "
    "affected, and the same issue was reported yesterday."
)


def _mock_openai_response(parsed: MaintenanceRequestAnalysis):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(parsed=parsed, refusal=None)
            )
        ],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=30),
    )


def _complete_analysis(
    *,
    property_name: str | None,
    location_detail: str | None,
    needs_clarification: bool,
) -> MaintenanceRequestAnalysis:
    return MaintenanceRequestAnalysis(
        property_name=property_name,
        location_detail=location_detail,
        asset="Central air conditioning system",
        category="HVAC",
        issue_summary="The air conditioning system has stopped working.",
        impact_summary="Approximately 120 employees are affected.",
        urgency_indicators=["Air conditioning outage", "Recurring issue"],
        missing_information=[],
        needs_clarification=needs_clarification,
    )


@pytest.mark.parametrize("raw_text", ["", "  \t\n"])
def test_empty_or_whitespace_request_raises_validation_error(raw_text):
    with pytest.raises(ValidationError):
        analyze_maintenance_request(raw_text)


def test_complete_mocked_response_parses_into_analysis():
    expected = _complete_analysis(
        property_name="Meridian Business Park",
        location_detail="Seventh floor",
        needs_clarification=False,
    )
    client = Mock()
    client.beta.chat.completions.parse.return_value = _mock_openai_response(
        expected
    )

    with (
        patch("app.services.triage_analyzer.OpenAI", return_value=client),
        patch(
            "app.services.triage_analyzer.load_openai_model",
            return_value="test-model",
        ),
    ):
        actual = analyze_maintenance_request(MERIDIAN_TICKET)

    assert actual == expected
    client.beta.chat.completions.parse.assert_called_once()


def test_missing_property_and_location_require_clarification():
    expected = _complete_analysis(
        property_name=None,
        location_detail=None,
        needs_clarification=True,
    )
    client = Mock()
    client.beta.chat.completions.parse.return_value = _mock_openai_response(
        expected
    )

    with (
        patch("app.services.triage_analyzer.OpenAI", return_value=client),
        patch(
            "app.services.triage_analyzer.load_openai_model",
            return_value="test-model",
        ),
    ):
        actual = analyze_maintenance_request(
            "The air conditioning has stopped working."
        )

    assert actual.property_name is None
    assert actual.location_detail is None
    assert actual.needs_clarification is True


@pytest.mark.integration
def test_live_meridian_hvac_ticket_against_openai():
    try:
        load_openai_model()
    except ValueError as exc:
        pytest.skip(f"Live OpenAI test requires valid .env configuration: {exc}")

    result = analyze_maintenance_request(MERIDIAN_TICKET)

    assert result.property_name == "Meridian Business Park"
    assert result.category == "HVAC"
    assert len(result.urgency_indicators) >= 1
