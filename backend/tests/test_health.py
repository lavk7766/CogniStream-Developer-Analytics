from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to CogniStream API"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_database_health_success():
    with patch(
        "app.routes.health.check_clickhouse_connection",
        return_value=True,
    ):
        response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json()["database"] == "ClickHouse"


def test_database_health_failure():
    with patch(
        "app.routes.health.check_clickhouse_connection",
        side_effect=RuntimeError("Database unavailable"),
    ):
        response = client.get("/health/database")

    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "unhealthy"
