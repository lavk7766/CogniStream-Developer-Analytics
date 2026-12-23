
import json
import tempfile
import unittest

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from ingestion.common.validation import write_quarantine_file
from ingestion.runner import run_ingestion


class TestAirflowCallableRunner(unittest.TestCase):

    def setUp(self):
        self.reference_time = datetime(
            2026, 12, 18, 12, 0,
            tzinfo=timezone.utc,
        )

    def test_run_ingestion_creates_output_and_returns_summary(self):

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = (
                Path(temp_dir)
                / "output"
                / "unified_events.json"
            )

            summary = run_ingestion(
                count_per_source=2,
                seed=42,
                project_id="COGNI-CORE",
                per_page=1,
                output_path=output_path,
                end_time=self.reference_time,
                generated_at=self.reference_time,
            )

            self.assertEqual(summary["status"], "success")
            self.assertEqual(summary["total_count"], 6)

            self.assertEqual(
                summary["source_counts"],
                {
                    "github": 2,
                    "slack": 2,
                    "vscode": 2,
                },
            )

            self.assertTrue(output_path.is_file())

            payload = json.loads(
                output_path.read_text(encoding="utf-8")
            )

            self.assertEqual(payload["total_count"], 6)
            self.assertEqual(len(payload["events"]), 6)

            self.assertEqual(
                summary["output_path"],
                str(output_path.resolve()),
            )

            self.assertNotIn("events", summary)

    def test_run_ingestion_rejects_negative_count(self):

        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                run_ingestion(
                    count_per_source=-1,
                    output_path=Path(temp_dir) / "output.json",
                )

    def test_run_ingestion_rejects_invalid_page_size(self):

        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                run_ingestion(
                    count_per_source=5,
                    per_page=0,
                    output_path=Path(temp_dir) / "output.json",
                )

    def test_run_ingestion_saves_invalid_records_to_quarantine(self):

        invalid_event = {
            "event_id": "invalid-001",
            "user_id": "",
            "source": "github",
            "event_type": "github.commit.created",
            "timestamp": "2026-12-18T10:30:00Z",
            "project_id": "COGNI-CORE",
            "metadata": {},
        }

        class FakeEvent:
            def to_dict(self):
                return invalid_event

        with tempfile.TemporaryDirectory() as temp_dir:
            quarantine_path = (
                Path(temp_dir) / "rejected_events.json"
            )

            output_path = (
                Path(temp_dir) / "unified_events.json"
            )

            with patch(
                "ingestion.runner.generate_all_events",
                return_value=[FakeEvent()],
            ), patch(
                "ingestion.runner.write_quarantine_file",
                side_effect=lambda rejected: write_quarantine_file(
                    rejected,
                    quarantine_path,
                ),
            ):
                summary = run_ingestion(
                    output_path=output_path,
                    generated_at=self.reference_time,
                )

            self.assertEqual(summary["status"], "success")
            self.assertEqual(summary["total_count"], 0)

            self.assertTrue(quarantine_path.exists())

            saved_records = json.loads(
                quarantine_path.read_text(encoding="utf-8")
            )

            self.assertEqual(len(saved_records), 1)

            self.assertEqual(
                saved_records[0]["original_record"],
                invalid_event,
            )

            self.assertEqual(
                saved_records[0]["status"],
                "rejected",
            )

            self.assertTrue(output_path.exists())


if __name__ == "__main__":
    unittest.main()
