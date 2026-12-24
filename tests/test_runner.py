
import unittest

from datetime import datetime, timezone
from unittest.mock import patch

from ingestion.runner import (
    generate_all_events,
    build_unified_payload,
)

from ingestion.common.schema import ActivityEvent, Source
from ingestion.common.source_client import MockEventSourceClient


class TestUnifiedRunner(unittest.TestCase):

    def setUp(self):
        self.reference_time = datetime(
            2026, 12, 18, 12, 0,
            tzinfo=timezone.utc,
        )

    def create_github_event(self):
        return ActivityEvent(
            event_id="github:owner/repo:commit:test123",
            user_id="developer_01",
            source=Source.GITHUB,
            event_type="github.commit.created",
            timestamp=self.reference_time,
            project_id="COGNI-CORE",
            metadata={
                "repository": "owner/repo",
                "commit_sha": "test123",
            },
        )

    def test_generates_correct_total(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        self.assertEqual(len(events), 75)

    def test_all_three_sources_are_present(self):
        events = generate_all_events(
            count_per_source=25,
            end_time=self.reference_time,
        )

        sources = {event.source.value for event in events}

        self.assertEqual(
            sources,
            {"github", "slack", "vscode"},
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

        self.assertEqual(payload["total_count"], 75)

        self.assertEqual(
            payload["source_counts"],
            {
                "github": 25,
                "slack": 25,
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

        self.assertEqual(len(events), 75)
        self.assertEqual(len(page_calls), 9)

        for source in ("github", "slack", "vscode"):
            source_pages = [
                page
                for called_source, page, _ in page_calls
                if called_source == source
            ]

            self.assertEqual(source_pages, [1, 2, 3])

    def test_negative_count_rejected(self):
        with self.assertRaises(ValueError):
            generate_all_events(count_per_source=-1)

    def test_invalid_github_mode_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "github_mode",
        ):
            generate_all_events(github_mode="invalid")

    def test_live_github_requires_owner_and_repo(self):
        with self.assertRaisesRegex(
            ValueError,
            "owner and repository are required",
        ):
            generate_all_events(
                github_mode="live",
                github_owner="owner",
                github_repo=None,
            )

    def test_live_github_mode_uses_existing_client(self):
        event = self.create_github_event()

        with patch(
            "ingestion.runner.GitHubRepositoryClient"
        ) as client_class:

            client = client_class.return_value.__enter__.return_value
            client.fetch_events.return_value = [event]

            events = generate_all_events(
                count_per_source=0,
                project_id="COGNI-CORE",
                per_page=10,
                github_mode="live",
                github_owner="owner",
                github_repo="repository",
                github_token="test-token",
                github_max_pages=2,
                end_time=self.reference_time,
            )

        client_class.assert_called_once_with(
            owner="owner",
            repo="repository",
            token="test-token",
            project_id="COGNI-CORE",
            per_page=10,
            max_pages=2,
        )

        client.fetch_events.assert_called_once()
        self.assertEqual(events, [event])

    def test_live_github_events_are_unified_with_mock_sources(self):
        event = self.create_github_event()

        with patch(
            "ingestion.runner.GitHubRepositoryClient"
        ) as client_class:

            client = client_class.return_value.__enter__.return_value
            client.fetch_events.return_value = [event]

            events = generate_all_events(
                count_per_source=5,
                github_mode="live",
                github_owner="owner",
                github_repo="repository",
                end_time=self.reference_time,
            )

        sources = {item.source.value for item in events}

        self.assertEqual(
            sources,
            {"github", "slack", "vscode"},
        )

        self.assertEqual(len(events), 11)

    def test_live_github_client_rejects_wrong_source(self):
        wrong_event = ActivityEvent(
            event_id="slack:event-001",
            user_id="developer_01",
            source=Source.SLACK,
            event_type="slack.message.created",
            timestamp=self.reference_time,
            project_id="COGNI-CORE",
            metadata={},
        )

        with patch(
            "ingestion.runner.GitHubRepositoryClient"
        ) as client_class:

            client = client_class.return_value.__enter__.return_value
            client.fetch_events.return_value = [wrong_event]

            with self.assertRaisesRegex(
                ValueError,
                "another source",
            ):
                generate_all_events(
                    count_per_source=0,
                    github_mode="live",
                    github_owner="owner",
                    github_repo="repository",
                )


if __name__ == "__main__":
    unittest.main()
