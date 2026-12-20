
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ingestion.validate_clickhouse_exports as export_validator


class TestClickHouseExportValidation(unittest.TestCase):

    def setUp(self):
        self.events = [
            {
                "event_id": f"{source}-001",
                "user_id": "dev_001",
                "project_id": "COGNI-CORE",
                "source": source,
                "event_type": f"{source}.activity.created",
                "timestamp": "2026-12-18T10:30:00Z",
                "metadata": {"activity": "test"},
            }
            for source in ("github", "slack", "vscode")
        ]

        self.raw = {
            "table": "cognistream.raw_events",
            "total_count": 3,
            "source_counts": {
                "github": 1,
                "slack": 1,
                "vscode": 1,
            },
            "records": [
                {
                    "source": event["source"],
                    "raw_payload": json.dumps(event),
                }
                for event in self.events
            ],
        }

        self.processed = {
            "table": "cognistream.processed_events",
            "total_count": 3,
            "source_counts": {
                "github": 1,
                "slack": 1,
                "vscode": 1,
            },
            "records": [
                {
                    "event_id": event["event_id"],
                    "user_id": event["user_id"],
                    "project_id": event["project_id"],
                    "source": event["source"],
                    "event_type": event["event_type"],
                    "event_timestamp": event["timestamp"],
                    "duration_seconds": None,
                    "metadata": json.dumps(event["metadata"]),
                }
                for event in self.events
            ],
        }

    def run_validator(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            raw_path = Path(temp_dir) / "raw.json"
            processed_path = Path(temp_dir) / "processed.json"

            raw_path.write_text(
                json.dumps(self.raw),
                encoding="utf-8",
            )
            processed_path.write_text(
                json.dumps(self.processed),
                encoding="utf-8",
            )

            with (
                patch.object(export_validator, "RAW_FILE", raw_path),
                patch.object(
                    export_validator,
                    "PROCESSED_FILE",
                    processed_path,
                ),
            ):
                return export_validator.validate_clickhouse_exports()

    def test_valid_exports_pass(self):
        errors = self.run_validator()
        self.assertEqual(errors, [])

    def test_duplicate_event_ids_rejected(self):
        self.raw["records"].append(self.raw["records"][0])
        self.processed["records"].append(
            self.processed["records"][0]
        )

        self.raw["total_count"] = 4
        self.processed["total_count"] = 4
        self.raw["source_counts"]["github"] = 2
        self.processed["source_counts"]["github"] = 2

        errors = self.run_validator()

        self.assertTrue(
            any("Duplicate raw event" in error for error in errors)
        )
        self.assertTrue(
            any(
                "Duplicate processed event" in error
                for error in errors
            )
        )

    def test_invalid_raw_json_rejected(self):
        self.raw["records"][0]["raw_payload"] = "{invalid json"

        errors = self.run_validator()

        self.assertTrue(
            any("Invalid raw_payload JSON" in error for error in errors)
        )

    def test_invalid_metadata_json_rejected(self):
        self.processed["records"][0]["metadata"] = "{invalid json"

        errors = self.run_validator()

        self.assertTrue(
            any("Invalid metadata JSON" in error for error in errors)
        )

    def test_timestamp_mismatch_rejected(self):
        self.processed["records"][0]["event_timestamp"] = (
            "2026-12-19T10:30:00Z"
        )

        errors = self.run_validator()

        self.assertTrue(
            any("Field mismatch" in error for error in errors)
        )

    def test_incorrect_table_name_rejected(self):
        self.processed["table"] = "cognistream.wrong_table"

        errors = self.run_validator()

        self.assertTrue(
            any(
                "Incorrect processed table identifier" in error
                for error in errors
            )
        )


if __name__ == "__main__":
    unittest.main()
