import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from ingestion.common.schema import ActivityEvent
from ingestion.common.clickhouse_adapter import serialize_clickhouse_batch
from ingestion.common.clickhouse_writer import ClickHouseWriter


class FakeClickHouseClient:
    def __init__(self, fail_processed_once=False):
        self.raw_rows = []
        self.processed_rows = []
        self.fail_processed_once = fail_processed_once

    def query(self, query, parameters):
        if "raw_payload" in query:
            rows = [
                (source, payload)
                for source, payload in self.raw_rows
                if source in parameters["sources"]
                and json.loads(payload)["event_id"] in parameters["event_ids"]
            ]
        else:
            rows = [
                row
                for row in self.processed_rows
                if row[3] in parameters["sources"]
                and row[0] in parameters["event_ids"]
            ]

        return SimpleNamespace(result_rows=rows)

    def insert(self, table, data, column_names, database):
        if table == "raw_events":
            self.raw_rows.extend(data)
        elif table == "processed_events":
            if self.fail_processed_once:
                self.fail_processed_once = False
                raise RuntimeError("Simulated processed insert failure")
            self.processed_rows.extend(data)
        else:
            raise ValueError(f"Unexpected table: {table}")


@pytest.fixture
def export_batch():
    event = ActivityEvent(
        event_id="writer-event-001",
        user_id="developer-001",
        source="github",
        event_type="commit",
        timestamp=datetime(2026, 12, 29, 10, 30, tzinfo=timezone.utc),
        project_id="cognistream",
        metadata={"repository": "CogniStream-Developer-Analytics"},
    )
    batch = serialize_clickhouse_batch([event])
    return batch["raw_events"], batch["processed_events"]


def test_insert_new_batch(export_batch):
    raw, processed = export_batch
    client = FakeClickHouseClient()
    writer = ClickHouseWriter(client)

    result = writer.insert_exports(raw, processed)

    assert result == {"raw_inserted": 1, "processed_inserted": 1}
    assert len(client.raw_rows) == 1
    assert len(client.processed_rows) == 1


def test_identical_batch_retry_is_skipped(export_batch):
    raw, processed = export_batch
    client = FakeClickHouseClient()
    writer = ClickHouseWriter(client)

    first = writer.insert_exports(raw, processed)
    second = writer.insert_exports(raw, processed)

    assert first == {"raw_inserted": 1, "processed_inserted": 1}
    assert second == {"raw_inserted": 0, "processed_inserted": 0}
    assert len(client.raw_rows) == 1
    assert len(client.processed_rows) == 1


def test_conflicting_raw_record_is_rejected(export_batch):
    raw, processed = export_batch
    client = FakeClickHouseClient()
    writer = ClickHouseWriter(client)

    writer.insert_exports(raw, processed)

    conflicting_raw = [dict(raw[0])]
    payload = json.loads(conflicting_raw[0]["raw_payload"])
    payload["event_type"] = "different_event"
    conflicting_raw[0]["raw_payload"] = json.dumps(payload)

    with pytest.raises(ValueError, match="conflict"):
        writer.insert_exports(conflicting_raw, processed)


def test_retry_recovers_after_processed_insert_failure(export_batch):
    raw, processed = export_batch
    client = FakeClickHouseClient(fail_processed_once=True)
    writer = ClickHouseWriter(client)

    with pytest.raises(RuntimeError, match="Simulated"):
        writer.insert_exports(raw, processed)

    assert len(client.raw_rows) == 1
    assert len(client.processed_rows) == 0

    result = writer.insert_exports(raw, processed)

    assert result == {"raw_inserted": 0, "processed_inserted": 1}
    assert len(client.raw_rows) == 1
    assert len(client.processed_rows) == 1
