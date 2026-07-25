# Architecture

## Overview

```mermaid
flowchart TD
    A[Airbnb iCal feed] -->|cron every 30 min| C[ical_sync]
    B[Booking.com iCal feed] -->|cron every 30 min| C
    C -->|upsert, color-coded| D[(Google Calendar)]

    E[Tally/Typeform form<br/>direct WhatsApp booking] -->|webhook| F[booking_intake]
    F --> D
    F --> G[(Google Sheets<br/>financial reporting)]

    D -->|daily check at 9:00 AM| H[cleaning_dispatch scheduler]
    H -->|cleaning checklist| I[WhatsApp staff group]

    C --> G
```

## Why this module split

Each module (`ical_sync`, `booking_intake`, `cleaning_dispatch`,
`financial_reporting`) has a single responsibility and only knows
about the others through the shared models (`src/models.py`).
Concretely, this means:

- Google Calendar could be swapped for another calendar provider
  without touching the commission calculation.
- `commission_calculator` or `cleaning_dispatch` can be tested with
  zero network dependency (see `tests/`).
- A new booking channel (e.g. a direct website) only adds a new
  "producer" of `Reservation` objects, not a rewrite of the pipeline.

## Google Calendar color coding

| Property size | Calendar color | colorId |
|---|---|---|
| Studio | Green (Basil) | 10 |
| Apartment | Blue (Blueberry) | 9 |
| Large 4-bedroom house | Red (Tomato) | 11 |

Defined in `src/models.py::CALENDAR_COLOR_BY_SIZE`, used by
`GoogleCalendarClient.upsert_reservation_event`.

## Idempotency

Every Calendar event is created with an `event_id` derived from
`reservation_id` (`res-{reservation_id}`). Re-syncing the same iCal
feed therefore updates the existing event instead of creating a
duplicate — critical at 95 properties, where the job runs every
30 minutes.

## Known limitation: enriching iCal data

Airbnb's and Booking.com's iCal feeds expose neither the guest's real
name nor the nightly rate (platform privacy policy). The parser
(`src/ical_sync/parser.py`) documents this explicitly rather than
hiding it: `nightly_rate` is left at `0.0` and must be enriched either
from the platform's own payout export, or entered manually in Sheets.
This is a deliberate design choice, not a hidden bug — the financial
report should never display an invented figure.

## Scheduling (cron / Cloud Scheduler)

| Job | Frequency | Script |
|---|---|---|
| iCal → Calendar sync | Every 30 min | `scripts/run_ical_sync.py` |
| WhatsApp cleaning dispatch | Every day at 9:00 AM (Africa/Dakar) | `scripts/run_daily_cleaning_check.py` |
| Direct booking intake | Real-time (webhook) | `src/booking_intake/webhook_receiver.py` |

In production: Cloud Scheduler + Cloud Run (or a simple cron job on a
small VPS, which is plenty at this scale).
