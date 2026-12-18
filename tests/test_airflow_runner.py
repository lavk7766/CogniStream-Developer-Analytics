
import json
import tempfile
import unittest

from datetime import datetime, timezone
from pathlib import Path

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
            self.assertEqual(summary["total_count"], 8)

            self.assertEqual(
                summary["source_counts"],
                {
                    "github": 2,
                    "slack": 2,
                    "jira": 2,
                    "vscode": 2,
                },
            )

            self.assertTrue(output_path.is_file())

            payload = json.loads(
                output_path.read_text(encoding="utf-8")
            )

            self.assertEqual(payload["total_count"], 8)
            self.assertEqual(len(payload["events"]), 8)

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


if __name__ == "__main__":
    unittest.main()
