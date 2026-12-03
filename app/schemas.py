"""Validated input and structured analysis schemas for maintenance triage."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MaintenanceCategory = Literal[
    "HVAC",
    "Electrical",
    "Plumbing",
    "Elevators",
    "Fire & Life Safety",
    "Structural",
    "Cleaning & Housekeeping",
    "Security & Access",
    "Other",
]


class MaintenanceRequestInput(BaseModel):
    """Validate a raw maintenance request before sending it for analysis."""

    model_config = ConfigDict(extra="forbid", strict=True)

    raw_text: str = Field(
        min_length=1,
        max_length=4000,
        description="Untrusted maintenance request text, up to 4000 characters.",
    )

    @field_validator("raw_text")
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Maintenance request cannot be blank.")
        return value


class MaintenanceRequestAnalysis(BaseModel):
    """Strictly structured facts extracted from a maintenance request."""

    model_config = ConfigDict(extra="forbid", strict=True)

    property_name: str | None = Field(
        description=(
            "Property or building name, only when explicitly stated in the "
            "request; otherwise null. Do not infer."
        )
    )
    location_detail: str | None = Field(
        description=(
            "Explicit location details such as floor, suite, zone, or room; "
            "otherwise null. Do not infer."
        )
    )
    asset: str | None = Field(
        description=(
            "Explicitly identified equipment or asset, including an asset tag "
            "if provided; otherwise null."
        )
    )
    category: MaintenanceCategory = Field(
        description="Best-fit maintenance category using one allowed value."
    )
    issue_summary: str = Field(
        description=(
            "Concise description of the reported issue using only stated "
            "facts; do not add diagnoses or assumptions."
        )
    )
    impact_summary: str = Field(
        description=(
            "Consequences explicitly stated in the request. Do not infer "
            "impact; use 'No impact stated.' when none is reported."
        )
    )
    urgency_indicators: list[str] = Field(
        description=(
            "Facts explicitly stated in the request that signal time "
            "sensitivity or operational risk, including service outages, "
            "recurring issues, affected people, urgent wording, active damage, "
            "entrapment, or safety hazards. Do not infer unstated facts."
        )
    )
    missing_information: list[str] = Field(
        description=(
            "Missing operational details that would help diagnose or dispatch "
            "the issue, such as building name, floor or zone, asset tag, or "
            "reporter contact. List only details not stated."
        )
    )
    needs_clarification: bool = Field(
        description=(
            "True when property, location, or issue details are ambiguous or "
            "insufficient to reliably identify the property, where the issue "
            "is, or what is wrong; otherwise false."
        )
    )
