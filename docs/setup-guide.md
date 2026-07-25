# Setup guide

## 1. Installation

```bash
git clone https://github.com/MrBoyard7/rental-ops-automation-agent.git
cd rental-ops-automation-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

By default `DRY_RUN=true`: nothing calls Google or WhatsApp, everything
stays in memory. This is the mode used by the demo and the tests.

## 2. Generate the demo dataset (95 properties)

```bash
python -m scripts.seed_demo_data
```

Writes `data/properties_sample.csv`.

## 3. Run the tests

```bash
pytest -v
```

## 4. Going to production

1. Create a Google Cloud service account with Calendar + Sheets
   scopes, enable the corresponding APIs, and share the target
   calendar and Google Sheet with the service account's email.
2. Create a WhatsApp Business app (Meta Cloud API) or a Twilio
   account, and grab the token and `phone_number_id`.
3. Fill in `.env` (see `.env.example`), set `DRY_RUN=false`.
4. Populate `data/ical_feeds.json` with `{property_id: ical_url}`
   for all 95 listings (available from each Airbnb/Booking listing's
   settings).
5. Deploy:
   - `scripts/run_ical_sync.py` and `scripts/run_daily_cleaning_check.py`
     as scheduled jobs (Cloud Scheduler + Cloud Run, or cron).
   - `src/booking_intake/webhook_receiver.py` as a web service
     (`uvicorn src.booking_intake.webhook_receiver:app`), pointed to
     by the Tally/Typeform webhook or an Apps Script trigger.
