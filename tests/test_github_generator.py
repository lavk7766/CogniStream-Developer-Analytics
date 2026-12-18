
import unittest
from datetime import datetime, timezone

from ingestion.github.generator import (
    generate_github_events,
    build_mock_api_response,
)


class TestGitHubGenerator(unittest.TestCase):

    def setUp(self):
        self.reference_time = datetime(
            2026, 12, 18, 12, 0,
            tzinfo=timezone.utc,
        )

    def test_correct_event_count(self):
        events = generate_github_events(
            count=25,
            end_time=self.reference_time,
        )

        self.assertEqual(len(events), 25)

    def test_all_events_use_github_source(self):
        events = generate_github_events(
            count=20,
            end_time=self.reference_time,
        )

        for event in events:
            self.assertEqual(event.source.value, "github")

    def test_events_have_unique_ids(self):
        events = generate_github_events(
            count=50,
            end_time=self.reference_time,
        )

        event_ids = [event.event_id for event in events]

        self.assertEqual(len(event_ids), len(set(event_ids)))

    def test_seed_produces_repeatable_data(self):
        first = generate_github_events(
            count=10,
            seed=42,
            end_time=self.reference_time,
        )

        second = generate_github_events(
            count=10,
            seed=42,
            end_time=self.reference_time,
        )

        self.assertEqual(
            [event.to_dict() for event in first],
            [event.to_dict() for event in second],
        )

    def test_events_are_chronologically_sorted(self):
        events = generate_github_events(
            count=25,
            end_time=self.reference_time,
        )

        timestamps = [event.timestamp for event in events]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_mock_api_pagination(self):
        events = generate_github_events(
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

    def test_negative_event_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_github_events(
                count=-1,
                end_time=self.reference_time,
            )


if __name__ == "__main__":
    unittest.main()
