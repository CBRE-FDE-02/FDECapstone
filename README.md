# RE-IQ Smart Maintenance Triage Lens — Day 01

The Day 01 Streamlit dashboard extracts nine structured fields from a
commercial property maintenance request. AI structures the reported facts;
human managers and deterministic rules handle dispatch in later days.

- `property_name` (`str | None`)
- `location_detail` (`str | None`)
- `asset` (`str | None`)
- `category` (`HVAC`, `Electrical`, `Plumbing`, `Elevators`,
  `Fire & Life Safety`, `Structural`, `Cleaning & Housekeeping`,
  `Security & Access`, or `Other`)
- `issue_summary` (`str`)
- `impact_summary` (`str`; reports only explicitly stated consequences)
- `urgency_indicators` (`list[str]`; explicitly reported indicators only)
- `missing_information` (`list[str]`; details needed to diagnose or dispatch)
- `needs_clarification` (`bool`)

## Windows PowerShell setup

From the project root, activate the Python 3.12 virtual environment and install
the dependencies:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `OPENAI_API_KEY` in `.env`; optionally set `OPENAI_MODEL` to another model
that supports the OpenAI Chat Completions Parse API. The setup command keeps an
existing `.env` untouched. Never commit `.env`.

## Run the dashboard

```powershell
streamlit run frontend\dashboard.py
```

The sidebar includes four sample tickets, including an adversarial prompt
injection case. Edit a loaded ticket or enter a request, then select **Analyze
Maintenance Request**. The dashboard shows extracted details, urgency
indicators, missing information, and the validated JSON payload. Requests are
escaped and wrapped in `<maintenance_request>` delimiters, and the model is
instructed to treat them as untrusted data.

## Engineering scope

This project is being built incrementally over ten days. Implement only the
requested day's scope; do not add future-day services, storage, scoring, or
agent workflows unless explicitly requested.

## Run tests

```powershell
python -m pytest -q
```

Tests mock the OpenAI client and do not require a live API request. The
dashboard itself requires a valid `OPENAI_API_KEY` to analyze tickets.
