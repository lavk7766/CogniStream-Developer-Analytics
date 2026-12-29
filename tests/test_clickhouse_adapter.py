from datetime import datetime, timezone

import pytest

from ingestion.common.schema import ActivityEvent
from ingestion.common.clickhouse_adapter import (
    serialize_clickhouse_batch,
    to_clickhouse_processed_record,
    to_clickhouse_raw_record,
)


@pytest.fixture
def sample_event():
    return ActivityEvent(
        event_id="event-001",
        user_id="developer-001",
        source="github",
        event_type="commit",
        timestamp=datetime(2026, 12, 29, 10, 30, tzinfo=timezone.utc),
        project_id="cognistream",
        metadata={"repository": "CogniStream-Developer-Analytics"},
    )


def test_raw_record_conversion(sample_event):
    record = to_clickhouse_raw_record(sample_event)

    assert record["source"] == "github"
    assert '"event_id":"event-001"' in record["raw_payload"]


def test_processed_record_conversion(sample_event):
    record = to_clickhouse_processed_record(sample_event)

    assert record["event_id"] == "event-001"
    assert record["user_id"] == "developer-001"
    assert record["source"] == "github"
    assert record["event_type"] == "commit"
    assert record["duration_seconds"] is None
    assert '"repository":"CogniStream-Developer-Analytics"' in record["metadata"]


def test_batch_serialization(sample_event):
    batch = serialize_clickhouse_batch([sample_event])

    raw_records = batch["raw_events"]
    processed_records = batch["processed_events"]

    assert len(raw_records) == 1
    assert len(processed_records) == 1
    assert raw_records[0]["source"] == processed_records[0]["source"]
    assert '"event_id":"event-001"' in raw_records[0]["raw_payload"]
    assert processed_records[0]["event_id"] == "event-001"


def test_batch_serialization_empty_input():
    batch = serialize_clickhouse_batch([])

    assert batch == {"raw_events": [], "processed_events": []}


def test_batch_serialization_rejects_invalid_event():
    with pytest.raises((TypeError, ValueError, KeyError)):
        serialize_clickhouse_batch([{"invalid": "event"}])
