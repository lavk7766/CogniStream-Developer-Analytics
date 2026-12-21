
import unittest

from ingestion.common.validation import (
    validate_event,
    validate_payload,
)


class TestEventValidation(unittest.TestCase):

    def setUp(self):
        self.event = {
            "event_id": "event-001",
            "user_id": "dev_001",
            "source": "github",
            "event_type": "github.commit.created",
            "timestamp": "2026-12-18T10:30:00Z",
            "project_id": "COGNI-CORE",
            "metadata": {"repository": "cognistream-api"},
        }

    def test_valid_event(self):
        self.assertEqual(validate_event(self.event), [])

    def test_nullable_project_id_accepted(self):
        event = self.event.copy()
        event["project_id"] = None

        self.assertEqual(validate_event(event), [])

    def test_empty_project_id_rejected(self):
        event = self.event.copy()
        event["project_id"] = ""

        errors = validate_event(event)

        self.assertTrue(any("project_id" in error for error in errors))

    def test_whitespace_project_id_rejected(self):
        event = self.event.copy()
        event["project_id"] = "   "

        errors = validate_event(event)

        self.assertTrue(any("project_id" in error for error in errors))

    def test_non_string_project_id_rejected(self):
        event = self.event.copy()
        event["project_id"] = 123

        errors = validate_event(event)

        self.assertTrue(any("project_id" in error for error in errors))

    def test_missing_project_id_rejected(self):
        event = self.event.copy()
        del event["project_id"]

        errors = validate_event(event)

        self.assertTrue(any("project_id" in error for error in errors))

    def test_missing_required_field(self):
        event = self.event.copy()
        del event["user_id"]

        errors = validate_event(event)

        self.assertTrue(any("user_id" in error for error in errors))

    def test_invalid_source(self):
        event = self.event.copy()
        event["source"] = "unknown"

        errors = validate_event(event)

        self.assertTrue(any("unsupported source" in error for error in errors))

    def test_mismatched_event_type(self):
        event = self.event.copy()
        event["event_type"] = "slack.message.created"

        errors = validate_event(event)

        self.assertTrue(any("does not match source" in error for error in errors))

    def test_invalid_timestamp(self):
        event = self.event.copy()
        event["timestamp"] = "not-a-date"

        errors = validate_event(event)

        self.assertTrue(any("invalid ISO" in error for error in errors))

    def test_naive_timestamp(self):
        event = self.event.copy()
        event["timestamp"] = "2026-12-18T10:30:00"

        errors = validate_event(event)

        self.assertTrue(any("timezone" in error for error in errors))

    def test_invalid_metadata(self):
        event = self.event.copy()
        event["metadata"] = "invalid"

        errors = validate_event(event)

        self.assertTrue(any("metadata" in error for error in errors))


class TestPayloadValidation(unittest.TestCase):

    def setUp(self):
        event = {
            "event_id": "event-001",
            "user_id": "dev_001",
            "source": "github",
            "event_type": "github.commit.created",
            "timestamp": "2026-12-18T10:30:00Z",
            "project_id": "COGNI-CORE",
            "metadata": {},
        }

        self.payload = {
            "generated_at": "2026-12-18T12:00:00Z",
            "total_count": 1,
            "source_counts": {
                "github": 1,
                "slack": 0,
                "vscode": 0,
            },
            "events": [event],
        }

    def test_valid_payload(self):
        self.assertEqual(validate_payload(self.payload), [])

    def test_valid_payload_with_nullable_project_id(self):
        payload = self.payload.copy()
        payload["events"] = [
            self.payload["events"][0].copy()
        ]
        payload["events"][0]["project_id"] = None

        self.assertEqual(validate_payload(payload), [])

    def test_total_count_mismatch(self):
        payload = self.payload.copy()
        payload["total_count"] = 5

        errors = validate_payload(payload)

        self.assertTrue(any("total_count mismatch" in error for error in errors))

    def test_duplicate_event_ids(self):
        payload = self.payload.copy()
        payload["events"] = [
            payload["events"][0],
            payload["events"][0],
        ]
        payload["total_count"] = 2
        payload["source_counts"] = {
            "github": 2,
            "slack": 0,
            "vscode": 0,
        }

        errors = validate_payload(payload)

        self.assertTrue(any("Duplicate" in error for error in errors))

    def test_source_count_mismatch(self):
        payload = self.payload.copy()
        payload["source_counts"]["github"] = 5

        errors = validate_payload(payload)

        self.assertTrue(any("Source count mismatch" in error for error in errors))

    def test_unsupported_source_count_rejected(self):
        payload = self.payload.copy()
        payload["source_counts"] = {
            **self.payload["source_counts"],
            "jira": 0,
        }

        errors = validate_payload(payload)

        self.assertTrue(
            any(
                "unsupported source count" in error.lower()
                for error in errors
            )
        )


if __name__ == "__main__":
    unittest.main()
