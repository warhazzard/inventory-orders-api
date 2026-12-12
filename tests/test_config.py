import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_loads_valid_env_and_redacts_secrets(monkeypatch):
    # Arrange
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:change_me@localhost:5432/inventory_dev",
    )
    monkeypatch.setenv("JWT_SECRET", "my-top-secret-secret")

    # Act
    settings = Settings(_env_file=None)

    # Assert
    assert settings.app_env == "development"
    assert settings.jwt_access_token_expire_minutes == 30
    assert settings.jwt_secret.get_secret_value() == "my-top-secret-secret"
    assert "my-top-secret-secret" not in str(settings)
    assert "my-top-secret-secret" not in repr(settings)


def test_settings_fails_when_required_secrets_missing(monkeypatch):
    # Arrange
    monkeypatch.delenv(
        "DATABASE_URL",
        raising=False,
    )
    monkeypatch.delenv("JWT_SECRET", raising=False)

    # Act and Assert
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_rejects_non_positive_token_expiry(monkeypatch):
    # Arrange
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:change_me@localhost:5432/inventory_dev",
    )
    monkeypatch.setenv("JWT_SECRET", "my-top-secret-secret")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "0")

    # Act and Assert
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
