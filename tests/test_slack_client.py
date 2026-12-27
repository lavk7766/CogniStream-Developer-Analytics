import unittest
from datetime import datetime, timezone

from ingestion.slack.client import SlackApiError, SlackWorkspaceClient


class FakeHttpJsonClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.closed = False

    def get_json(self, path, params=None):
        self.calls.append((path, dict(params or {})))
        if not self.responses:
            raise AssertionError("No fake Slack response left")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def close(self):
        self.closed = True


class TestSlackWorkspaceClient(unittest.TestCase):
    def make_client(self, responses, **kwargs):
        fake = FakeHttpJsonClient(responses)
        client = SlackWorkspaceClient(
            token="xoxb-test-token",
            channel_ids=["C_TEST"],
            http_client=fake,
            **kwargs,
        )
        return client, fake

    def test_fetches_cursor_pages_and_normalizes_messages(self):
        client, fake = self.make_client([
            {
                "ok": True,
                "messages": [
                    {"type": "message", "user": "U001", "ts": "1735689600.123456", "text": "do not persist", "reply_count": 1, "reactions": [{"name": "thumbsup", "count": 2}]},
                    {"type": "message", "subtype": "bot_message", "user": "B001", "ts": "1735689601.000000"},
                ],
                "response_metadata": {"next_cursor": "CURSOR_2"},
            },
            {
                "ok": True,
                "messages": [
                    {"type": "message", "user": "U002", "ts": "1735689602.000001", "thread_ts": "1735689599.000000"}
                ],
                "response_metadata": {"next_cursor": ""},
            },
        ])

        events = client.fetch_events()

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].event_id, "slack:C_TEST:1735689600.123456")
        self.assertEqual(events[0].user_id, "U001")
        self.assertEqual(events[0].source.value, "slack")
        self.assertEqual(events[0].event_type, "slack.message.created")
        self.assertEqual(events[0].metadata["reaction_count"], 2)
        self.assertNotIn("text", events[0].metadata)
        self.assertEqual(events[1].event_type, "slack.message.thread_reply")
        self.assertEqual(fake.calls[1][1]["cursor"], "CURSOR_2")

    def test_maps_slack_user_to_canonical_user(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [{"type": "message", "user": "U_SLACK", "ts": "1735689600.000001"}], "response_metadata": {}}
        ], user_id_map={"U_SLACK": "dev_001"})
        events = client.fetch_events()
        self.assertEqual(events[0].user_id, "dev_001")

    def test_sets_project_id_to_none_by_default(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [{"type": "message", "user": "U001", "ts": "1735689600.000001"}], "response_metadata": {}}
        ])
        self.assertIsNone(client.fetch_events()[0].project_id)

    def test_api_ok_false_raises_safe_error(self):
        client, _ = self.make_client([{"ok": False, "error": "missing_scope"}])
        with self.assertRaisesRegex(SlackApiError, "missing_scope"):
            client.fetch_events()

    def test_invalid_messages_shape_rejected(self):
        client, _ = self.make_client([{"ok": True, "messages": {}, "response_metadata": {}}])
        with self.assertRaises(SlackApiError):
            client.fetch_events()

    def test_repeated_cursor_rejected(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [], "response_metadata": {"next_cursor": "SAME"}},
            {"ok": True, "messages": [], "response_metadata": {"next_cursor": "SAME"}},
        ])
        with self.assertRaisesRegex(SlackApiError, "repeated pagination cursor"):
            client.fetch_events()

    def test_max_page_limit_is_enforced(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [], "response_metadata": {"next_cursor": "NEXT"}},
        ], max_pages=1)
        with self.assertRaisesRegex(RuntimeError, "maximum of 1 pages"):
            client.fetch_events()

    def test_thread_replies_are_fetched_when_enabled(self):
        client, fake = self.make_client([
            {
                "ok": True,
                "messages": [{"type": "message", "user": "U001", "ts": "1735689600.000000", "reply_count": 1}],
                "response_metadata": {},
            },
            {
                "ok": True,
                "messages": [
                    {"type": "message", "user": "U001", "ts": "1735689600.000000"},
                    {"type": "message", "user": "U002", "ts": "1735689605.000000", "thread_ts": "1735689600.000000"},
                ],
                "response_metadata": {},
            },
        ], include_thread_replies=True)
        events = client.fetch_events()
        self.assertEqual(len(events), 2)
        self.assertEqual(events[1].event_type, "slack.message.thread_reply")
        self.assertEqual(fake.calls[1][0], "conversations.replies")

    def test_missing_user_is_skipped(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [{"type": "message", "ts": "1735689600.000000"}], "response_metadata": {}}
        ])
        self.assertEqual(client.fetch_events(), [])

    def test_system_message_subtypes_are_skipped(self):
        client, _ = self.make_client([
            {
                "ok": True,
                "messages": [
                    {"type": "message", "subtype": "channel_join", "user": "U001", "ts": "1735689600.000000"},
                    {"type": "message", "subtype": "bot_message", "user": "B001", "ts": "1735689601.000000"},
                ],
                "response_metadata": {},
            }
        ])
        self.assertEqual(client.fetch_events(), [])

    def test_invalid_timestamp_is_rejected(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [{"type": "message", "user": "U001", "ts": "not-a-timestamp"}], "response_metadata": {}}
        ])
        with self.assertRaises(ValueError):
            client.fetch_events()

    def test_timestamp_is_utc_and_microsecond_precise(self):
        client, _ = self.make_client([
            {"ok": True, "messages": [{"type": "message", "user": "U001", "ts": "1735689600.123456"}], "response_metadata": {}}
        ])
        event = client.fetch_events()[0]
        self.assertEqual(event.timestamp, datetime(2025, 1, 1, 0, 0, 0, 123456, tzinfo=timezone.utc))

    def test_channel_ids_must_be_non_empty_unique(self):
        with self.assertRaises(ValueError):
            SlackWorkspaceClient("token", [], http_client=FakeHttpJsonClient([]))
        with self.assertRaises(ValueError):
            SlackWorkspaceClient("token", ["C1", "C1"], http_client=FakeHttpJsonClient([]))

    def test_constructor_validates_token_and_page_size(self):
        with self.assertRaises(ValueError):
            SlackWorkspaceClient(" ", ["C1"], http_client=FakeHttpJsonClient([]))
        with self.assertRaises(ValueError):
            SlackWorkspaceClient("token", ["C1"], limit=1000, http_client=FakeHttpJsonClient([]))


if __name__ == "__main__":
    unittest.main()
