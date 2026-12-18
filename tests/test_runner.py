
import unittest

from datetime import datetime, timezone
from unittest.mock import patch

from ingestion.runner import (
    generate_all_events,
    build_unified_payload,
)

from ingestion.common.source_client import MockEventSourceClient


class TestUnifiedRunner(unittest.TestCase):

    def setUp(self):
        self.reference_time = datetime(
            2026, 12, 18, 12, 0,
            tzinfo=timezone.utc,
        )

    def test_generates_correct_total(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )
        self.assertEqual(len(events), 100)

    def test_all_four_sources_are_present(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        sources = {event.source.value for event in events}

        self.assertEqual(
            sources,
            {"github", "slack", "jira", "vscode"},
        )

    def test_all_event_ids_are_unique(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        ids = [event.event_id for event in events]

        self.assertEqual(len(ids), len(set(ids)))

    def test_events_are_chronologically_sorted(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        timestamps = [event.timestamp for event in events]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_generation_is_repeatable(self):
        first = generate_all_events(
            count_per_source=10,
            seed=42,
            end_time=self.reference_time,
        )

        second = generate_all_events(
            count_per_source=10,
            seed=42,
            end_time=self.reference_time,
        )

        self.assertEqual(
            [event.to_dict() for event in first],
            [event.to_dict() for event in second],
        )

    def test_source_counts_are_correct(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        payload = build_unified_payload(
            events,
            generated_at=self.reference_time,
        )

        self.assertEqual(payload["total_count"], 100)

        self.assertEqual(
            payload["source_counts"],
            {
                "github": 25,
                "slack": 25,
                "jira": 25,
                "vscode": 25,
            },
        )

    def test_runner_extracts_all_pages_for_each_source(self):
        page_calls = []
        original_fetch_page = MockEventSourceClient.fetch_page

        def tracked_fetch_page(client, page=1, per_page=100):
            page_calls.append(
                (client.source.value, page, per_page)
            )

            return original_fetch_page(
                client,
                page=page,
                per_page=per_page,
            )

        with patch.object(
            MockEventSourceClient,
            "fetch_page",
            new=tracked_fetch_page,
        ):
            events = generate_all_events(
                count_per_source=25,
                per_page=10,
                end_time=self.reference_time,
            )

        self.assertEqual(len(events), 100)
        self.assertEqual(len(page_calls), 12)

        for source in ("github", "slack", "jira", "vscode"):
            source_pages = [
                page
                for called_source, page, _ in page_calls
                if called_source == source
            ]

            self.assertEqual(source_pages, [1, 2, 3])

    def test_negative_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_all_events(count_per_source=-1)


if __name__ == "__main__":
    unittest.main()
