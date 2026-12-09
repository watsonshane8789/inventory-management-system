# ============================================================================================================"
# C O P Y R I G H T
# ------------------------------------------------------------------------------------------------------------
# \copyright (C) 2026 Cariad SE. All rights reserved.
# ============================================================================================================

"""Tests for Settings: default mode values and env var overrides."""

import pytest
from pydantic import ValidationError
from step_api.config import Settings


def test_defaults_are_mock_mode() -> None:
    settings = Settings(_env_file=None)
    assert settings.codebeamer_mode == "mock"
    assert settings.simhub_mode == "mock"


def test_reads_mode_from_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEBEAMER_MODE", "real")
    monkeypatch.setenv("SIMHUB_MODE", "real")
    settings = Settings(_env_file=None)
    assert settings.codebeamer_mode == "real"
    assert settings.simhub_mode == "real"


def test_log_level_reads_from_env_var_case_insensitive(monkeypatch: pytest.MonkeyPatch) -> None:
    # Proves an infra-set LOG_LEVEL (e.g. Azure Container Apps env var) takes
    # effect with no code change: real env vars always win over .env/defaults.
    monkeypatch.setenv("LOG_LEVEL", "debug")
    settings = Settings(_env_file=None)
    assert settings.log_level == "DEBUG"


def test_cors_allow_origins_accepts_csv_string(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "http://a.example, http://b.example")
    settings = Settings(_env_file=None)
    assert settings.cors_allow_origins == ["http://a.example", "http://b.example"]


def test_azure_frontdoor_id_is_not_required_when_validation_is_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AZURE_FRONTDOOR_ID", raising=False)

    settings = Settings(_env_file=None)

    assert settings.azure_frontdoor_id is None


def test_azure_frontdoor_id_is_required_when_validation_is_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AZURE_FRONTDOOR_ID", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None, is_frontdoor_validation_enabled=True)


def test_mock_mode_with_no_codebeamer_settings() -> None:
    """Mock mode should work without any CodeBeamer configuration set."""
    settings = Settings(_env_file=None)
    assert settings.codebeamer_mode == "mock"
    # All CodeBeamer real-mode settings should be None or have safe defaults
    assert settings.codebeamer_base_url is None
    assert settings.codebeamer_verify_ssl is True
    assert settings.codebeamer_requirement_tracker_id is None
    assert settings.codebeamer_test_case_tracker_id is None
    assert settings.codebeamer_scenario_tracker_id is None


def test_simhub_project_id_defaults_to_the_group_adas_project(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SIMHUB_PROJECT_ID", raising=False)

    settings = Settings(_env_file=None)

    assert settings.simhub_project_id == "f4b19f77-bd8f-4dd9-ae44-38be70f1d68f"


def test_simhub_project_id_reads_from_env_var(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIMHUB_PROJECT_ID", "another-project")

    settings = Settings(_env_file=None)

    assert settings.simhub_project_id == "another-project"
  
