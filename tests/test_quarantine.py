
import json
import tempfile
import unittest

from pathlib import Path

from ingestion.common.validation import (
    validate_and_separate_events,
    write_quarantine_file,
)


class TestQuarantineHandling(unittest.TestCase):

    def setUp(self):
        self.valid_event = {
            "event_id": "event-001",
            "user_id": "dev_001",
            "source": "github",
            "event_type": "github.commit.created",
            "timestamp": "2026-12-18T10:30:00Z",
            "project_id": "COGNI-CORE",
            "metadata": {"repository": "cognistream-api"},
        }

    def test_valid_event_is_accepted(self):
        accepted, rejected = validate_and_separate_events(
            [self.valid_event]
        )

        self.assertEqual(len(accepted), 1)
        self.assertEqual(len(rejected), 0)

    def test_invalid_event_is_rejected(self):
        invalid_event = self.valid_event.copy()
        invalid_event["user_id"] = ""

        accepted, rejected = validate_and_separate_events(
            [invalid_event]
        )

        self.assertEqual(len(accepted), 0)
        self.assertEqual(len(rejected), 1)
        self.assertTrue(rejected[0]["rejection_reasons"])

    def test_duplicate_event_is_rejected(self):
        accepted, rejected = validate_and_separate_events(
            [self.valid_event, self.valid_event.copy()]
        )

        self.assertEqual(len(accepted), 1)
        self.assertEqual(len(rejected), 1)
        self.assertTrue(
            any(
                "duplicate event_id" in reason
                for reason in rejected[0]["rejection_reasons"]
            )
        )

    def test_original_invalid_record_is_preserved(self):
        invalid_event = self.valid_event.copy()
        invalid_event["metadata"] = "invalid"

        _, rejected = validate_and_separate_events([invalid_event])

        self.assertEqual(
            rejected[0]["original_record"],
            invalid_event,
        )

    def test_quarantine_file_is_created(self):
        invalid_event = self.valid_event.copy()
        invalid_event["user_id"] = ""

        _, rejected = validate_and_separate_events([invalid_event])

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "rejected_events.json"

            result = write_quarantine_file(rejected, path)

            self.assertTrue(path.exists())
            self.assertEqual(result, str(path.resolve()))

            saved_data = json.loads(
                path.read_text(encoding="utf-8")
            )

            self.assertEqual(len(saved_data), 1)
            self.assertEqual(saved_data[0]["status"], "rejected")

    def test_existing_quarantine_records_are_preserved(self):
        invalid_event = self.valid_event.copy()
        invalid_event["user_id"] = ""

        _, rejected = validate_and_separate_events([invalid_event])

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "rejected_events.json"
            path.write_text(
                json.dumps([{"status": "previous rejection"}]),
                encoding="utf-8",
            )

            write_quarantine_file(rejected, path)

            saved_data = json.loads(
                path.read_text(encoding="utf-8")
            )

            self.assertEqual(len(saved_data), 2)


if __name__ == "__main__":
    unittest.main()
