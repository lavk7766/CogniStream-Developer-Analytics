
import json
import unittest
from datetime import datetime, timezone

from ingestion.common.clickhouse_adapter import (
    serialize_clickhouse_batch,
    to_clickhouse_processed_record,
    to_clickhouse_raw_record,
)
from ingestion.common.schema import ActivityEvent, Source


class TestClickHouseAdapter(unittest.TestCase):

    def create_event(self):
        return ActivityEvent(
            event_id="github-001",
            user_id="user_01",
            source=Source.GITHUB,
            event_type="github.commit.created",
            timestamp=datetime(
                2026, 12, 18, 10, 30, tzinfo=timezone.utc
            ),
            project_id="COGNI-CORE",
            metadata={
                "repository": "cognistream-api",
                "branch": "develop",
                "files_changed": 4,
            },
        )

    def test_raw_record_contains_expected_fields(self):
        record = to_clickhouse_raw_record(self.create_event())

        self.assertEqual(
            set(record.keys()),
            {"source", "raw_payload"},
        )
        self.assertEqual(record["source"], "github")

    def test_raw_payload_preserves_original_event(self):
        event = self.create_event()
        record = to_clickhouse_raw_record(event)

        payload = json.loads(record["raw_payload"])

        self.assertEqual(payload["event_id"], event.event_id)
        self.assertEqual(payload["user_id"], event.user_id)
        self.assertEqual(payload["project_id"], event.project_id)
        self.assertEqual(payload["source"], "github")

    def test_processed_record_field_mapping(self):
        record = to_clickhouse_processed_record(
            self.create_event()
        )

        self.assertEqual(record["event_id"], "github-001")
        self.assertEqual(record["user_id"], "user_01")
        self.assertEqual(record["project_id"], "COGNI-CORE")
        self.assertEqual(record["source"], "github")
        self.assertEqual(
            record["event_timestamp"],
            "2026-12-18T10:30:00Z",
        )

    def test_metadata_is_json_serialized(self):
        record = to_clickhouse_processed_record(
            self.create_event()
        )

        self.assertIsInstance(record["metadata"], str)

        metadata = json.loads(record["metadata"])

        self.assertEqual(
            metadata["repository"],
            "cognistream-api",
        )
        self.assertEqual(metadata["files_changed"], 4)

    def test_duration_is_null(self):
        record = to_clickhouse_processed_record(
            self.create_event()
        )

        self.assertIsNone(record["duration_seconds"])

    def test_serialized_dictionary_is_supported(self):
        event_dict = self.create_event().to_dict()

        record = to_clickhouse_processed_record(event_dict)

        self.assertEqual(record["event_id"], "github-001")

    def test_batch_serializes_both_table_formats(self):
        events = [
            self.create_event(),
            self.create_event(),
        ]

        result = serialize_clickhouse_batch(events)

        self.assertEqual(len(result["raw_events"]), 2)
        self.assertEqual(len(result["processed_events"]), 2)

    def test_empty_batch(self):
        result = serialize_clickhouse_batch([])

        self.assertEqual(result["raw_events"], [])
        self.assertEqual(result["processed_events"], [])

    def test_non_json_serializable_metadata_rejected(self):
        event = self.create_event()

        invalid_event = ActivityEvent(
            event_id=event.event_id,
            user_id=event.user_id,
            source=event.source,
            event_type=event.event_type,
            timestamp=event.timestamp,
            project_id=event.project_id,
            metadata={"invalid": object()},
        )

        with self.assertRaises(ValueError):
            to_clickhouse_processed_record(invalid_event)


if __name__ == "__main__":
    unittest.main()
