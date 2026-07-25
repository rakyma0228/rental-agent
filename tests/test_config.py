from src.config import Settings


def test_settings_defaults_when_env_vars_absent(monkeypatch):
    for var in [
        "GOOGLE_CALENDAR_ID",
        "WHATSAPP_PROVIDER",
        "TIMEZONE",
        "DRY_RUN",
        "INTAKE_WEBHOOK_SECRET",
    ]:
        monkeypatch.delenv(var, raising=False)

    settings = Settings()

    assert settings.google_calendar_id == "primary"
    assert settings.whatsapp_provider == "meta_cloud_api"
    assert settings.timezone == "Africa/Dakar"
    assert settings.dry_run is True
    assert settings.intake_webhook_secret == "dev-secret"


def test_settings_reads_overrides_from_env(monkeypatch):
    monkeypatch.setenv("GOOGLE_CALENDAR_ID", "custom-calendar")
    monkeypatch.setenv("DRY_RUN", "false")

    settings = Settings()

    assert settings.google_calendar_id == "custom-calendar"
    assert settings.dry_run is False
