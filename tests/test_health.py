from fastapi.testclient import TestClient

from app.db.session import get_db_session
from app.main import app


def test_health_live_returns_ok():
    # Arrange
    client = TestClient(app)
    # Act
    response = client.get("/api/v1/health/live")
    # Assert
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "ok"}


def test_health_ready_returns_ready(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:change_me@localhost:5432/inventory_test",
    )
    monkeypatch.setenv("JWT_SECRET", "test-only-jwt-secret-value")

    with TestClient(app) as client:
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_health_ready_returns_503_when_db_unavailable():
    class FailingSession:
        async def execute(self, *_args, **_kwargs):
            raise RuntimeError("secret-db-password-must-not-leak")

    async def override_get_db_session():
        yield FailingSession()

    app.dependency_overrides[get_db_session] = override_get_db_session
    try:
        client = TestClient(app)
        response = client.get("/api/v1/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "code": "database_unavailable",
        "detail": "Database is not ready",
    }
    assert "secret-db-password-must-not-leak" not in response.text
