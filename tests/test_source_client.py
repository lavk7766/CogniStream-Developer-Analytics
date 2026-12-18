
import unittest

from datetime import datetime, timezone

from ingestion.common.schema import ActivityEvent, Source

from ingestion.common.source_client import (
    MockEventSourceClient,
    extract_all_events,
)


class TestMockEventSourceClient(unittest.TestCase):

    def setUp(self):
        self.events = [
            ActivityEvent(
                event_id=f"event-{i}",
                user_id="dev_001",
                source=Source.GITHUB,
                event_type="github.commit.created",
                timestamp=datetime(
                    2026, 12, 18, 10, i,
                    tzinfo=timezone.utc,
                ),
                project_id="COGNI-CORE",
                metadata={"commit_number": i},
            )
            for i in range(10)
        ]

        self.client = MockEventSourceClient(
            Source.GITHUB,
            self.events,
        )

    def test_fetch_first_page(self):
        response = self.client.fetch_page(
            page=1,
            per_page=4,
        )

        self.assertEqual(len(response["events"]), 4)
        self.assertTrue(response["has_next_page"])

    def test_fetch_second_page(self):
        response = self.client.fetch_page(
            page=2,
            per_page=4,
        )

        self.assertEqual(len(response["events"]), 4)
        self.assertEqual(response["page"], 2)

    def test_extract_all_pages(self):
        extracted = extract_all_events(
            self.client,
            per_page=4,
        )

        self.assertEqual(len(extracted), 10)

    def test_extracted_events_are_sorted(self):
        extracted = extract_all_events(
            self.client,
            per_page=3,
        )

        timestamps = [
            event.timestamp for event in extracted
        ]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_empty_dataset(self):
        client = MockEventSourceClient(
            Source.GITHUB,
            [],
        )

        extracted = extract_all_events(client)

        self.assertEqual(extracted, [])

    def test_invalid_page_rejected(self):
        with self.assertRaises(ValueError):
            self.client.fetch_page(page=0)

    def test_invalid_page_size_rejected(self):
        with self.assertRaises(ValueError):
            self.client.fetch_page(per_page=0)

    def test_source_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            MockEventSourceClient(
                Source.SLACK,
                self.events,
            )


if __name__ == "__main__":
    unittest.main()
