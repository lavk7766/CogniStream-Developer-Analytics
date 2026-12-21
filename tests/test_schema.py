
import unittest
from datetime import datetime, timezone, timedelta

from ingestion.common.schema import ActivityEvent


class TestActivityEvent(unittest.TestCase):

    def create_event(self, **overrides):
        data = {
            "event_id": "test-event-001",
            "user_id": "dev_001",
            "source": "github",
            "event_type": "github.commit.created",
            "timestamp": datetime(
                2026, 12, 18, 10, 30,
                tzinfo=timezone.utc
            ),
            "project_id": "COGNI-CORE",
            "metadata": {"repository": "cognistream-api"},
        }

        data.update(overrides)
        return ActivityEvent(**data)

    def test_event_creation(self):
        event = self.create_event()

        self.assertEqual(event.source.value, "github")
        self.assertEqual(event.user_id, "dev_001")
        self.assertEqual(event.project_id, "COGNI-CORE")

    def test_event_serialization(self):
        event = self.create_event()
        event_data = event.to_dict()

        self.assertEqual(event_data["event_id"], "test-event-001")
        self.assertEqual(event_data["source"], "github")
        self.assertEqual(event_data["timestamp"], "2026-12-18T10:30:00Z")

    def test_event_round_trip(self):
        event = self.create_event()

        restored = ActivityEvent.from_dict(event.to_dict())

        self.assertEqual(event, restored)

    def test_nullable_project_id_creation(self):
        event = self.create_event(project_id=None)

        self.assertIsNone(event.project_id)

    def test_nullable_project_id_serialization(self):
        event = self.create_event(project_id=None)
        event_data = event.to_dict()

        self.assertIn("project_id", event_data)
        self.assertIsNone(event_data["project_id"])

    def test_nullable_project_id_round_trip(self):
        event = self.create_event(project_id=None)

        restored = ActivityEvent.from_dict(event.to_dict())

        self.assertEqual(event, restored)
        self.assertIsNone(restored.project_id)

    def test_empty_project_id_rejected(self):
        with self.assertRaises(ValueError):
            self.create_event(project_id="")

    def test_whitespace_project_id_rejected(self):
        with self.assertRaises(ValueError):
            self.create_event(project_id="   ")

    def test_non_string_project_id_rejected(self):
        with self.assertRaises(ValueError):
            self.create_event(project_id=123)

    def test_timezone_normalization(self):
        timestamp = datetime(
            2026, 12, 18, 12, 30,
            tzinfo=timezone(timedelta(hours=2))
        )

        event = self.create_event(timestamp=timestamp)

        self.assertEqual(
            event.timestamp.isoformat(),
            "2026-12-18T10:30:00+00:00"
        )

    def test_naive_timestamp_rejected(self):
        timestamp = datetime(2026, 12, 18, 10, 30)

        with self.assertRaises(ValueError):
            self.create_event(timestamp=timestamp)

    def test_invalid_source_rejected(self):
        with self.assertRaises(ValueError):
            self.create_event(source="unsupported")


if __name__ == "__main__":
    unittest.main()
