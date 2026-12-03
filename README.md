# RE-IQ Smart Maintenance Triage Lens — Day 02

RE-IQ is an enterprise commercial real estate maintenance-intake project,
built incrementally. The Streamlit dashboard extracts nine structured fields
from maintenance requests. AI structures only the reported facts; human
managers and deterministic rules handle dispatch in later days.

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

## Day 02 architecture

- `app/config.py` loads and validates environment settings and configures
  console plus rotating-file logging.
- `app/schemas.py` validates input and defines the strict Pydantic response
  schema used by OpenAI Structured Outputs.
- `app/prompts/` contains versioned prompts. User-provided text is escaped,
  wrapped in `<maintenance_request>` tags, and treated as untrusted input.
- `app/services/` owns triage orchestration, bounded Tenacity retries for
  transient OpenAI errors, refusal handling, and sanitized latency/token
  telemetry.
- `app/exceptions.py` defines the application and service exception types.
- `frontend/` contains the Streamlit user interface; `tests/` contains
  deterministic mocked tests and a separately marked live integration test.
- Application logs are written to `logs/reiq.log` with rotation (2 MB, three
  backups). The dashboard sidebar exposes the active model, prompt version,
  retry limit, and the most recent five log lines.

This day does not add FastAPI, SQLite, NetworkX, ChromaDB, or multi-agent lease
workflows.

## Environment configuration

Create `.env` from `.env.example` and set `OPENAI_API_KEY`. The key is required,
must not be a placeholder, and must never be committed or logged.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Yes | — | Secret API credential for OpenAI |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | OpenAI model supporting Chat Completions Parse |
| `OPENAI_MAX_RETRIES` | No | `3` | Maximum attempts for transient API failures |
| `OPENAI_TIMEOUT_SECONDS` | No | `30.0` | OpenAI request timeout in seconds |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |

## Windows PowerShell setup

Run these commands from the project root using Python 3.12 and the project
virtual environment:

```powershell
Set-Location C:\Projects\re-iq
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` to provide a valid `OPENAI_API_KEY`. The copy command leaves an
existing `.env` unchanged.

## Run the dashboard

From the project root, either launch command works:

```powershell
streamlit run frontend\dashboard.py
```

```powershell
python -m streamlit run frontend\dashboard.py
```

The sidebar includes four sample tickets, including an adversarial prompt
injection case. Edit a loaded ticket or enter a request, then select **Analyze
Maintenance Request**. The dashboard shows extracted details, urgency
indicators, missing information, and the validated JSON payload. Expand
**System & Telemetry Status** to inspect configuration values and recent logs.

## Git branching workflow

Start each change from an up-to-date `main` branch, work on a focused feature or
fix branch, then push it and open a pull request to `main`:

```powershell
git switch main
git pull --ff-only
git switch -c feat/day-02-dashboard-telemetry
# Make and verify the change
git add -- frontend\dashboard.py README.md
git commit -m "Add dashboard telemetry status"
git push -u origin feat/day-02-dashboard-telemetry
```

Use `fix/<short-description>` for bug fixes and `feat/<short-description>` for
features. Review and merge through a pull request rather than committing
directly to `main`.

## Run tests

The offline suite uses mocked OpenAI responses and does not incur API cost:

```powershell
python -m pytest -m "not integration" -v
```

Run the complete suite, including the live OpenAI integration test when valid
credentials are configured:

```powershell
python -m pytest -v
```
