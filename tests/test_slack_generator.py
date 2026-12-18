
import unittest
from datetime import datetime, timezone

from ingestion.slack.generator import (
    generate_slack_events,
    build_mock_api_response,
)


class TestSlackGenerator(unittest.TestCase):

    def setUp(self):
        self.reference_time = datetime(
            2026, 12, 18, 12, 0,
            tzinfo=timezone.utc,
        )

    def test_correct_event_count(self):
        events = generate_slack_events(
            count=25,
            end_time=self.reference_time,
        )
        self.assertEqual(len(events), 25)

    def test_all_events_use_slack_source(self):
        events = generate_slack_events(
            count=20,
            end_time=self.reference_time,
        )

        for event in events:
            self.assertEqual(event.source.value, "slack")

    def test_unique_event_ids(self):
        events = generate_slack_events(
            count=50,
            end_time=self.reference_time,
        )

        ids = [event.event_id for event in events]

        self.assertEqual(len(ids), len(set(ids)))

    def test_repeatable_generation(self):
        first = generate_slack_events(
            count=10,
            seed=42,
            end_time=self.reference_time,
        )

        second = generate_slack_events(
            count=10,
            seed=42,
            end_time=self.reference_time,
        )

        self.assertEqual(
            [event.to_dict() for event in first],
            [event.to_dict() for event in second],
        )

    def test_chronological_order(self):
        events = generate_slack_events(
            count=25,
            end_time=self.reference_time,
        )

        timestamps = [event.timestamp for event in events]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_valid_activity_types(self):
        events = generate_slack_events(
            count=100,
            end_time=self.reference_time,
        )

        for event in events:
            self.assertTrue(
                event.event_type.startswith("slack.")
            )

    def test_mock_api_pagination(self):
        events = generate_slack_events(
            count=10,
            end_time=self.reference_time,
        )

        response = build_mock_api_response(
            events,
            page=2,
            per_page=4,
        )

        self.assertEqual(response["total_count"], 10)
        self.assertEqual(len(response["events"]), 4)
        self.assertTrue(response["has_next_page"])

    def test_negative_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_slack_events(
                count=-1,
                end_time=self.reference_time,
            )


if __name__ == "__main__":
    unittest.main()
