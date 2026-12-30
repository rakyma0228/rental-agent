# Rental Ops Automation Agent

[![CI](https://github.com/MrBoyard7/rental-ops-automation-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/MrBoyard7/rental-ops-automation-agent/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/MrBoyard7/rental-ops-automation-agent/branch/main/graph/badge.svg)](https://codecov.io/gh/MrBoyard7/rental-ops-automation-agent)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![FastAPI](https://img.shields.io/badge/built%20with-FastAPI-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Google Calendar API](https://img.shields.io/badge/Google-Calendar%20%26%20Sheets%20API-4285F4.svg?logo=google&logoColor=white)](https://developers.google.com/calendar)
[![WhatsApp Cloud API](https://img.shields.io/badge/WhatsApp-Cloud%20API-25D366.svg?logo=whatsapp&logoColor=white)](https://developers.facebook.com/docs/whatsapp/cloud-api)

**End-to-end automation for short-term rental operations** — multi-platform
synchronization (Airbnb / Booking.com), direct bookings via WhatsApp,
automated cleaning dispatch, and real-time financial reporting.

Built as a technical showcase based on a real short-term rental management
case (95 properties, a team of 10-15 cleaning staff). The code runs fully
end to end in demo mode (no real data, no network calls required) and is
ready to be wired up to real Google Cloud / WhatsApp Business credentials
for production use.

## The problem

A property management company running 95 listings currently coordinates,
by hand:

- The calendar of each listing across 2+ platforms (Airbnb, Booking.com)
- Direct bookings negotiated over WhatsApp
- Cleaning scheduling after every check-out, with the right checklist
  depending on the property's size
- Management commission calculation and cleaning cost tracking for
  monthly owner reports

Without automation, every additional property adds a linear amount of
manual work — and errors (double bookings, missed cleanings, missing
invoice lines) grow with volume.

## The solution

A pipeline made of 4 independent modules, built around two "dashboards"
the team already knows: **Google Calendar** and **Google Sheets**.

```mermaid
flowchart LR
    A[Airbnb/Booking iCal] --> S[Automated sync]
    F[Direct booking form] --> S
    S --> CAL[(Google Calendar<br/>color-coded)]
    S --> SHEET[(Google Sheets<br/>financial reporting)]
    CAL --> W[Daily 9 AM check]
    W --> WA[WhatsApp cleaning team]
```

Detailed diagram, design decisions and known limitations:
[`docs/architecture.md`](docs/architecture.md).

| Module                    | Role                                                                                                                  |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `src/ical_sync`           | Fetches Airbnb/Booking iCal feeds, creates/updates Google Calendar events, automatically color-coded by property size |
| `src/booking_intake`      | FastAPI webhook that receives the direct booking form submission and blocks the dates in Calendar                     |
| `src/cleaning_dispatch`   | Daily job: detects the day's check-outs, sends the right cleaning checklist to the property's WhatsApp group          |
| `src/financial_reporting` | Computes the management commission and cleaning cost, writes one row per reservation to Google Sheets                 |

## Quick start

```bash
pip install -r requirements.txt
python -m scripts.seed_demo_data        # generates 95 demo properties
pytest -v                                 # test suite, all in DRY_RUN mode
python -m scripts.run_daily_cleaning_check   # example run of the cleaning dispatch
```

No API key is required to explore the code: `DRY_RUN=true` by default
(see `.env.example`), everything runs in memory. Full production setup
guide: [`docs/setup-guide.md`](docs/setup-guide.md).

## Tech stack and design decisions

- **Python 3.9+**, FastAPI for the webhook, Pydantic for validating the
  booking form's input.
- **google-api-python-client** for Calendar + Sheets — no third-party
  abstraction layer, direct and well-documented access to the official
  API.
- **WhatsApp Cloud API (Meta)** as the default implementation, with an
  alternative Twilio implementation behind the same interface
  (`src/cleaning_dispatch/whatsapp_client.py`) — see the detailed
  recommendation below.
- Every external client (`GoogleCalendarClient`, `GoogleSheetsClient`,
  `WhatsAppClient`) exposes a `dry_run` mode: the entire pipeline is
  testable with no network and no credentials, which is what made it
  possible to write a real test suite (`tests/`) instead of documentation
  alone.

## Mapping the client's requirements to the code

This project starts from a real requirement posted by a 95-property
property management company. Here's how each requirement is addressed:

**Recommended WhatsApp API and form builder (question asked by the client):**

- _WhatsApp_: **Meta WhatsApp Cloud API** rather than Twilio at this
  volume — no third-party platform fee on top of Meta's own pricing,
  direct control over message templates, and a free conversation tier
  that's more than enough for internal use (staff dispatch, not
  marketing). Twilio still makes sense if the client already has Twilio
  infrastructure for other needs (SMS, voice) and prefers consolidated
  billing.
- _Form builder_: **Tally** — free, native webhooks, conditional
  fields (useful for adapting the fields based on property size),
  without Typeform's free-tier response volume limits.

**Platform synchronization + color coding** → `src/ical_sync/`,
color rules in `src/models.py::CALENDAR_COLOR_BY_SIZE`.

**Direct WhatsApp bookings via a form** → `src/booking_intake/`,
a webhook that creates the Calendar event and the financial row in one
call.

**Automated cleaning dispatch** → `src/cleaning_dispatch/`, templates
per property size in `templates.py`, tested in
`tests/test_cleaning_dispatch.py`.

**Financial reporting with commission and cleaning costs** →
`src/financial_reporting/commission_calculator.py`, tested in
`tests/test_commission_calculator.py`.

## Example proposal structure

As a reference point, for a project of this scope (95 properties, 4
integrations):

| Item                                 | Estimate                                                                  |
| ------------------------------------ | ------------------------------------------------------------------------- |
| iCal sync + Calendar color coding    | 3-4 days                                                                  |
| Direct booking form + webhook        | 2 days                                                                    |
| Automated WhatsApp cleaning dispatch | 3 days                                                                    |
| Google Sheets financial reporting    | 2 days                                                                    |
| Testing, deployment, team training   | 2-3 days                                                                  |
| **Total**                            | **~12-14 working days**, fixed price to be discussed based on exact scope |

Post-launch support is typically offered as a monthly retainer (fixes,
template adjustments, onboarding new properties).

## Tests

```bash
pytest -v
```

Covers: iCal parsing, commission calculation, cleaning dispatch, and
correct Calendar color assignment by property size. See
`.github/workflows/ci.yml` for continuous integration.

## Development

```bash
pip install -r requirements-dev.txt   # adds black + pytest-cov on top of requirements.txt
black src tests scripts               # auto-format the codebase
pytest -v --cov=src --cov-report=term # run tests with a coverage report
```

CI runs black in check-only mode and uploads coverage to Codecov on every
push — see the badges at the top of this file.

## Known limitations

Documented plainly in [`docs/architecture.md`](docs/architecture.md):
notably, Airbnb/Booking iCal feeds don't expose the booking's rate
(a platform limitation, not a code limitation) — the pipeline flags
this explicitly instead of showing a made-up number in the report.
