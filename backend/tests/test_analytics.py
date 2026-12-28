from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@patch("app.routes.analytics.get_clickhouse_client")
def test_analytics_overview(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_client.query.return_value.result_rows = [
        (75, 3, datetime(2026, 12, 22, 10, 30, tzinfo=timezone.utc))
    ]

    response = client.get("/api/v1/analytics/overview")

    assert response.status_code == 200
    assert response.json()["total_events"] == 75
    assert response.json()["active_developers"] == 3
    mock_client.close.assert_called_once()


@patch("app.routes.analytics.get_clickhouse_client")
def test_analytics_activity(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_client.query.side_effect = [
        MagicMock(
            result_rows=[
                ("2026-12-21", "github", 10),
                ("2026-12-21", "slack", 5),
                ("2026-12-22", "vscode", 8),
            ]
        ),
        MagicMock(
            result_rows=[
                ("github", 10),
                ("slack", 5),
                ("vscode", 8),
            ]
        ),
    ]

    response = client.get("/api/v1/analytics/activity")

    assert response.status_code == 200
    data = response.json()

    assert len(data["daily"]) == 2
    assert data["daily"][0]["github"] == 10
    assert data["source_totals"][0] == {
        "source": "github",
        "events": 10,
    }
    assert mock_client.query.call_count == 2
    mock_client.close.assert_called_once()


def test_analytics_rejects_unsupported_source():
    response = client.get(
        "/api/v1/analytics/overview",
        params={"source": "jira"},
    )

    assert response.status_code == 400
    assert "Unsupported source" in response.json()["detail"]


def test_analytics_rejects_invalid_date_range():
    response = client.get(
        "/api/v1/analytics/overview",
        params={
            "start_date": "2026-12-22",
            "end_date": "2026-12-20",
        },
    )

    assert response.status_code == 400
    assert "start_date cannot be after end_date" in response.json()["detail"]


@patch("app.routes.analytics.get_clickhouse_client")
def test_analytics_filters_are_parameterized(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    mock_client.query.return_value.result_rows = [(12, 2, None)]

    response = client.get(
        "/api/v1/analytics/overview",
        params={
            "start_date": "2026-12-20",
            "end_date": "2026-12-22",
            "source": "GITHUB",
            "user_id": "user-1",
            "project_id": "project-1",
        },
    )

    assert response.status_code == 200

    query_args = mock_client.query.call_args
    parameters = query_args.kwargs["parameters"]

    assert parameters["start_date"] == date(2026, 12, 20)
    assert parameters["end_date"] == date(2026, 12, 22)
    assert parameters["source"] == "github"
    assert parameters["user_id"] == "user-1"
    assert parameters["project_id"] == "project-1"
    mock_client.close.assert_called_once()


@patch("app.routes.analytics.get_clickhouse_client")
def test_analytics_context_switching(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_client.query.return_value.result_rows = [
        ("2026-12-21", 2),
        ("2026-12-23", 1),
    ]

    response = client.get(
        "/api/v1/analytics/context-switching",
        params={
            "start_date": "2026-12-20",
            "end_date": "2026-12-23",
            "source": "jira",
            "user_id": "user-1",
            "project_id": "project-1",
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_switches"] == 3
    assert data["daily"] == [
        {"date": "2026-12-20", "switches": 0},
        {"date": "2026-12-21", "switches": 2},
        {"date": "2026-12-22", "switches": 0},
        {"date": "2026-12-23", "switches": 1},
    ]

    query_args = mock_client.query.call_args
    sql = query_args.args[0]
    parameters = query_args.kwargs["parameters"]

    assert "lagInFrame" in sql
    assert "lower(source) IN ('github', 'slack', 'vscode')" in sql
    assert "PARTITION BY user_id, toDate(event_timestamp)" in sql
    assert "ORDER BY event_timestamp, event_id" in sql
    assert "source" not in parameters
    assert parameters["user_id"] == "user-1"
    assert parameters["project_id"] == "project-1"
    mock_client.close.assert_called_once()


def test_context_switching_rejects_invalid_date_range():
    response = client.get(
        "/api/v1/analytics/context-switching",
        params={
            "start_date": "2026-12-23",
            "end_date": "2026-12-20",
        },
    )

    assert response.status_code == 400
    assert "start_date cannot be after end_date" in response.json()["detail"]
