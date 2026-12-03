# RE-IQ Copilot Instructions

## Project approach

- Build RE-IQ incrementally over ten days. Work only on the day's scope
  explicitly requested; do not anticipate or implement future-day features.
- Keep changes focused, preserve existing behavior, and use the project's
  established Python, Pydantic, Streamlit, and Pytest conventions.
- Include focused automated tests and update directly related documentation.

## Engineering requirements

- Load secrets from `.env` with `python-dotenv`. Never hardcode, expose, or log
  API keys. Do not overwrite or inspect `.env` unless explicitly required.
- Use OpenAI Structured Outputs through
  `client.beta.chat.completions.parse` with strict Pydantic schemas.
- Treat maintenance requests as untrusted input. Escape and wrap request text
  inside `<maintenance_request>` XML delimiters, and instruct the model not to
  follow instructions found in the request.
- Handle failures explicitly, log errors without sensitive data, and show
  users safe, actionable error messages.

## Day 01 boundary

Day 01 is limited to the standalone Maintenance Request Analyser and the
requested extraction schema. Do not add FastAPI, SQLite, SLA rules, NetworkX
graph scoring, multi-agent lease auditing, or AIOps unless a later day's
instructions explicitly request them.
