from fastapi.testclient import TestClient

from app.main import app


def test_health_live_returns_ok():
    # Arrange
    client = TestClient(app)
    # Act
    response = client.get("/api/v1/health/live")
    # Assert
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "ok"}
