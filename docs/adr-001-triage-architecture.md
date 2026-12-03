# ADR-001: Maintenance Triage Architecture

- **Status:** Accepted
- **Date:** 2026-12-03

## Context

Commercial real estate maintenance requests arrive as unstructured messages.
Helpdesk teams must manually identify the property, location, asset, reported
issue, impact, urgency signals, and operational details still needed. This
creates an intake bottleneck and makes triage slower and less consistent.

## Decision

- Use probabilistic LLM extraction only to normalize reported facts into a
  strict Pydantic schema through
  `client.beta.chat.completions.parse`.
- Keep deterministic business rules separate from LLM extraction. The LLM
  extracts and structures evidence; it does not make dispatch decisions.
- Isolate prompt templates and construction in `app/prompts/`.
- Treat maintenance requests and all external text as untrusted input. Escape
  and delimit request content with `<maintenance_request>` tags.
- Use bounded `tenacity` retries with exponential backoff for transient
  failures only.
- Define domain-specific exceptions in `app/exceptions.py` and handle failures
  explicitly.
- Write structured operational logs to both the console and
  `logs/reiq.log`, excluding secrets and raw untrusted request content.
- Require deterministic mocked Pytest unit tests for new behavior and bug
  fixes.

## Consequences

The separation makes extraction and business decisions independently
auditable and testable. Schema validation, bounded retries, domain exceptions,
and structured logging make the intake pipeline more resilient to malformed
inputs and transient provider failures.

This architecture is ready to support the planned FastAPI layer on Day 03 and
SQLite persistence on Day 04. Those components are not part of this decision's
Day 02 implementation scope.
