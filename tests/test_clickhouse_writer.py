
import unittest
import json
from datetime import datetime, timezone
from unittest.mock import MagicMock

from ingestion.common.clickhouse_adapter import (
    to_clickhouse_processed_record,
    to_clickhouse_raw_record,
)
from ingestion.common.clickhouse_writer import (
    ClickHouseWriter,
    PROCESSED_COLUMNS,
)
from ingestion.common.schema import ActivityEvent, Source

from types import SimpleNamespace

class TestClickHouseWriter(unittest.TestCase):

    def setUp(self):
        self.client = MagicMock()
        self.writer = ClickHouseWriter(self.client)
        self.client.query.return_value.result_rows = []
        self.event = ActivityEvent(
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
            },
        )

        self.raw = to_clickhouse_raw_record(self.event)
        self.processed = to_clickhouse_processed_record(self.event)

    def test_insert_raw_records(self):
        count = self.writer.insert_raw_records([self.raw])

        self.assertEqual(count, 1)
        self.client.insert.assert_called_once()

        call = self.client.insert.call_args.kwargs
        self.assertEqual(call["table"], "raw_events")
        self.assertEqual(call["database"], "cognistream")
        self.assertEqual(call["column_names"], ["source", "raw_payload"])

    def test_insert_processed_records(self):
        count = self.writer.insert_processed_records([self.processed])

        self.assertEqual(count, 1)

        call = self.client.insert.call_args.kwargs
        self.assertEqual(call["table"], "processed_events")
        self.assertEqual(call["column_names"], list(PROCESSED_COLUMNS))

        inserted_row = call["data"][0]
        self.assertEqual(inserted_row[0], "github-001")
        self.assertEqual(inserted_row[1], "user_01")
        self.assertEqual(inserted_row[5].tzinfo, timezone.utc)
        self.assertIsNone(inserted_row[6])

    def test_nullable_project_id_is_preserved(self):
        record = dict(self.processed)
        record["project_id"] = None

        count = self.writer.insert_processed_records([record])

        self.assertEqual(count, 1)

        inserted_row = self.client.insert.call_args.kwargs["data"][0]
        self.assertIsNone(inserted_row[2])

    def test_empty_project_id_rejected(self):
        record = dict(self.processed)
        record["project_id"] = ""

        with self.assertRaises(ValueError):
            self.writer.insert_processed_records([record])

        self.client.insert.assert_not_called()

    def test_whitespace_project_id_rejected(self):
        record = dict(self.processed)
        record["project_id"] = "   "

        with self.assertRaises(ValueError):
            self.writer.insert_processed_records([record])

        self.client.insert.assert_not_called()

    def test_non_string_project_id_rejected(self):
        record = dict(self.processed)
        record["project_id"] = 123

        with self.assertRaises(ValueError):
            self.writer.insert_processed_records([record])

        self.client.insert.assert_not_called()

    def test_insert_both_exports(self):
        result = self.writer.insert_exports(
            [self.raw],
            [self.processed],
        )

        self.assertEqual(
            result,
            {"raw_inserted": 1, "processed_inserted": 1},
        )
        self.assertEqual(self.client.insert.call_count, 2)

    def test_repeated_export_batch_is_idempotent(self):
        processed_rows, _ = (
            ClickHouseWriter._prepare_processed_records(
                [self.processed]
            )
        )

        self.client.query.side_effect = [
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(
                result_rows=[
                    ("github", self.raw["raw_payload"])
                ]
            ),
            SimpleNamespace(result_rows=processed_rows),
        ]

        first_result = self.writer.insert_exports(
            [self.raw],
            [self.processed],
        )

        second_result = self.writer.insert_exports(
            [self.raw],
            [self.processed],
        )

        self.assertEqual(
            first_result,
            {"raw_inserted": 1, "processed_inserted": 1},
        )

        self.assertEqual(
            second_result,
            {"raw_inserted": 0, "processed_inserted": 0},
        )

        self.assertEqual(self.client.insert.call_count, 2)

    def test_partial_failure_retry_inserts_only_missing_processed(self):
        processed_rows, _ = (
            ClickHouseWriter._prepare_processed_records(
                [self.processed]
            )
        )

        self.client.query.side_effect = [
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(
                result_rows=[
                    ("github", self.raw["raw_payload"])
                ]
            ),
            SimpleNamespace(result_rows=[]),
        ]

        self.client.insert.side_effect = [
            None,
            RuntimeError("simulated processed insert failure"),
            None,
        ]

        with self.assertRaisesRegex(
            RuntimeError,
            "simulated processed insert failure",
        ):
            self.writer.insert_exports(
                [self.raw],
                [self.processed],
            )

        retry_result = self.writer.insert_exports(
            [self.raw],
            [self.processed],
        )

        self.assertEqual(
            retry_result,
            {"raw_inserted": 0, "processed_inserted": 1},
        )

        self.assertEqual(self.client.insert.call_count, 3)

        calls = self.client.insert.call_args_list

        self.assertEqual(calls[0].kwargs["table"], "raw_events")
        self.assertEqual(calls[1].kwargs["table"], "processed_events")
        self.assertEqual(calls[2].kwargs["table"], "processed_events")

    def test_conflicting_existing_raw_payload_rejected(self):
        changed_payload = json.loads(self.raw["raw_payload"])
        changed_payload["metadata"]["branch"] = "different-branch"

        self.client.query.side_effect = [
            SimpleNamespace(
                result_rows=[
                    (
                        "github",
                        json.dumps(changed_payload),
                    )
                ]
            ),
            SimpleNamespace(result_rows=[]),
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Raw event identity conflict",
        ):
            self.writer.insert_exports(
                [self.raw],
                [self.processed],
            )

        self.client.insert.assert_not_called()
    def test_existing_processed_event_missing_from_raw_inserts_only_raw(self):
        processed_rows, _ = (
            ClickHouseWriter._prepare_processed_records(
                [self.processed]
            )
        )

        self.client.query.side_effect = [
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(result_rows=processed_rows),
        ]

        result = self.writer.insert_exports(
            [self.raw],
            [self.processed],
        )

        self.assertEqual(
            result,
            {"raw_inserted": 1, "processed_inserted": 0},
        )

        self.assertEqual(self.client.insert.call_count, 1)

        call = self.client.insert.call_args.kwargs
        self.assertEqual(call["table"], "raw_events")
    def test_conflicting_existing_processed_record_rejected(self):
        processed_rows, _ = (
            ClickHouseWriter._prepare_processed_records(
                [self.processed]
            )
        )

        conflicting_row = list(processed_rows[0])
        conflicting_row[1] = "different-user"

        self.client.query.side_effect = [
            SimpleNamespace(result_rows=[]),
            SimpleNamespace(result_rows=[conflicting_row]),
        ]

        with self.assertRaisesRegex(
            ValueError,
            "Processed event identity conflict",
        ):
            self.writer.insert_exports(
                [self.raw],
                [self.processed],
            )

        self.client.insert.assert_not_called()
    def test_processed_insert_failure_propagates_after_raw_insert(self):
        self.client.insert.side_effect = [
            None,
            RuntimeError("simulated processed insert failure"),
        ]

        with self.assertRaisesRegex(
            RuntimeError,
            "simulated processed insert failure",
        ):
            self.writer.insert_exports(
                [self.raw],
                [self.processed],
            )

        # First insert (raw_events) succeeded in the mock.
        # Second insert (processed_events) raised an exception.
        self.assertEqual(self.client.insert.call_count, 2)

        calls = self.client.insert.call_args_list

        self.assertEqual(
            calls[0].kwargs["table"],
            "raw_events",
        )

        self.assertEqual(
            calls[1].kwargs["table"],
            "processed_events",
        )
    def test_raw_insert_failure_prevents_processed_insert(self):
        self.client.insert.side_effect = RuntimeError(
            "simulated raw insert failure"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "simulated raw insert failure",
        ):
            self.writer.insert_exports(
                [self.raw],
                [self.processed],
            )

        # Raw insertion was attempted once and failed.
        self.assertEqual(self.client.insert.call_count, 1)

        # Processed insertion must never be attempted.
        first_call = self.client.insert.call_args.kwargs

        self.assertEqual(first_call["table"], "raw_events")
    def test_mismatched_exports_rejected_before_insert(self):
        with self.assertRaises(ValueError):
            self.writer.insert_exports(
                [],
                [self.processed],
            )

        self.client.insert.assert_not_called()

    def test_duplicate_raw_events_rejected(self):
        with self.assertRaises(ValueError):
            self.writer.insert_raw_records([self.raw, self.raw])

        self.client.insert.assert_not_called()

    def test_invalid_duration_rejected(self):
        invalid = dict(self.processed)
        invalid["duration_seconds"] = -5

        with self.assertRaises(ValueError):
            self.writer.insert_processed_records([invalid])

        self.client.insert.assert_not_called()

    def test_naive_timestamp_rejected(self):
        invalid = dict(self.processed)
        invalid["event_timestamp"] = "2026-12-18T10:30:00"

        with self.assertRaises(ValueError):
            self.writer.insert_processed_records([invalid])

        self.client.insert.assert_not_called()

    def test_empty_batch_does_not_call_database(self):
        result = self.writer.insert_exports([], [])

        self.assertEqual(
            result,
            {"raw_inserted": 0, "processed_inserted": 0},
        )
        self.client.insert.assert_not_called()

    def test_invalid_table_identifier_rejected(self):
        with self.assertRaises(ValueError):
            ClickHouseWriter(
                self.client,
                database="cognistream; DROP TABLE users",
            )

        self.client.insert.assert_not_called()


if __name__ == "__main__":
    unittest.main()
