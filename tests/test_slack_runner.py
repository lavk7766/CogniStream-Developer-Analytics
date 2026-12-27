import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from ingestion.common.schema import ActivityEvent, Source
from ingestion.runner import fetch_live_slack_events, generate_all_events


def make_event(event_id: str, source: Source) -> ActivityEvent:
    return ActivityEvent(
        event_id=event_id,
        user_id=f"{source.value}-user-1",
        source=source,
        event_type=f"{source.value}.test.event",
        timestamp=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
        project_id=None,
        metadata={},
    )


class FakeSlackWorkspaceClient:
    def __init__(self, events):
        self.events = events
        self.fetch_called = False
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.closed = True

    def fetch_events(self):
        self.fetch_called = True
        return self.events


class TestSlackRunnerIntegration(unittest.TestCase):
    def test_live_slack_helper_returns_normalized_slack_events(self):
        event = make_event("slack-1", Source.SLACK)
        fake_client = FakeSlackWorkspaceClient([event])
        with patch("ingestion.runner.SlackWorkspaceClient", return_value=fake_client) as factory:
            result = fetch_live_slack_events(
                token="xoxb-test",
                channel_ids=["C_TEST"],
                per_page=15,
                max_pages=3,
            )
        self.assertEqual(result, [event])
        self.assertTrue(fake_client.fetch_called)
        self.assertTrue(fake_client.closed)
        factory.assert_called_once_with(
            token="xoxb-test",
            channel_ids=["C_TEST"],
            project_id=None,
            limit=15,
            max_pages=3,
            include_thread_replies=False,
        )

    def test_live_slack_mode_uses_slack_client_and_keeps_other_mocks(self):
        github_event = make_event("github-1", Source.GITHUB)
        slack_event = make_event("slack-1", Source.SLACK)
        vscode_event = make_event("vscode-1", Source.VSCODE)

        mock_generators = [
            ("github", lambda **kwargs: [github_event]),
            ("slack", lambda **kwargs: []),
            ("vscode", lambda **kwargs: [vscode_event]),
        ]
        with (
            patch("ingestion.runner.GENERATORS", mock_generators),
            patch("ingestion.runner.fetch_live_slack_events", return_value=[slack_event]) as slack_fetch,
        ):
            result = generate_all_events(
                count_per_source=1,
                slack_mode="live",
                slack_token="xoxb-test",
                slack_channel_ids=["C_TEST"],
            )

        self.assertEqual({event.source for event in result}, {Source.GITHUB, Source.SLACK, Source.VSCODE})
        self.assertEqual(len(result), 3)
        slack_fetch.assert_called_once()
        self.assertEqual(result, sorted(result, key=lambda event: (event.timestamp, event.event_id)))

    def test_live_slack_mode_requires_token_and_channel_ids(self):
        with self.assertRaisesRegex(ValueError, "SLACK_BOT_TOKEN"):
            generate_all_events(slack_mode="live", slack_channel_ids=["C_TEST"])
        with self.assertRaisesRegex(ValueError, "channel ID"):
            generate_all_events(slack_mode="live", slack_token="xoxb-test", slack_channel_ids=[])

    def test_invalid_slack_mode_rejected(self):
        with self.assertRaisesRegex(ValueError, "slack_mode"):
            generate_all_events(slack_mode="streaming")


if __name__ == "__main__":
    unittest.main()
