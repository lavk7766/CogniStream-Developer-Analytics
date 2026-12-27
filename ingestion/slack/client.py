from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Protocol, Sequence

from ingestion.common.http_client import ApiClientError, HttpJsonClient
from ingestion.common.schema import ActivityEvent, Source

logger = logging.getLogger("cognistream.slack")


class JsonGetClient(Protocol):
    """Small interface implemented by HttpJsonClient and test doubles."""

    def get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any: ...

    def close(self) -> None: ...


class SlackApiError(ApiClientError):
    """Raised when Slack returns an unsuccessful Web API response."""


class SlackWorkspaceClient:
    """Read Slack conversation history and normalize messages.

    Channel IDs are supplied explicitly. The bot must be a member of each
    channel and the token must have the matching history scope:
    channels:history for public channels, groups:history for private channels.

    Thread replies are optional because they require additional API calls.
    Message text is deliberately not copied into event metadata.
    """

    BASE_URL = "https://slack.com/api/"

    def __init__(
        self,
        token: str,
        channel_ids: Sequence[str],
        project_id: str | None = None,
        limit: int = 100,
        max_pages: int = 100,
        include_thread_replies: bool = False,
        user_id_map: Mapping[str, str] | None = None,
        channel_names: Mapping[str, str] | None = None,
        http_client: JsonGetClient | None = None,
    ) -> None:
        if not isinstance(token, str) or not token.strip():
            raise ValueError("Slack bot token must be a non-empty string")
        if isinstance(channel_ids, (str, bytes)) or not isinstance(channel_ids, Sequence):
            raise TypeError("channel_ids must be a sequence of channel IDs")

        normalized_channels = [
            channel.strip()
            for channel in channel_ids
            if isinstance(channel, str) and channel.strip()
        ]
        if not normalized_channels:
            raise ValueError("At least one Slack channel ID is required")
        if len(normalized_channels) != len(set(normalized_channels)):
            raise ValueError("Slack channel IDs must be unique")

        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 999:
            raise ValueError("limit must be an integer between 1 and 999")
        if not isinstance(max_pages, int) or isinstance(max_pages, bool) or max_pages < 1:
            raise ValueError("max_pages must be a positive integer")
        if not isinstance(include_thread_replies, bool):
            raise TypeError("include_thread_replies must be a boolean")
        if project_id is not None and (not isinstance(project_id, str) or not project_id.strip()):
            raise ValueError("project_id must be a non-empty string or None")

        self.source = Source.SLACK
        self.token = token
        self.channel_ids = normalized_channels
        self.project_id = project_id
        self.limit = limit
        self.max_pages = max_pages
        self.include_thread_replies = include_thread_replies
        self.user_id_map = dict(user_id_map or {})
        self.channel_names = dict(channel_names or {})
        self._owns_http_client = http_client is None
        self.http = http_client or HttpJsonClient(
            base_url=self.BASE_URL,
            token=token,
            timeout=(3.05, 20),
            max_attempts=3,
            backoff_factor=1.0,
        )

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        response = self.http.get_json(method, params=params)
        if not isinstance(response, dict):
            raise SlackApiError(f"Slack {method} response must be a JSON object")
        if response.get("ok") is not True:
            error = response.get("error", "unknown_error")
            raise SlackApiError(f"Slack {method} failed: {error}")
        return response

    def _fetch_cursor_pages(
        self,
        method: str,
        result_key: str,
        base_params: dict[str, Any],
    ) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        cursor: str | None = None
        seen_cursors: set[str] = set()

        for page_number in range(1, self.max_pages + 1):
            params = dict(base_params)
            if cursor:
                params["cursor"] = cursor

            response = self._request(method, params)
            items = response.get(result_key)
            if not isinstance(items, list):
                raise SlackApiError(
                    f"Slack {method} response field '{result_key}' must be a list"
                )
            if any(not isinstance(item, dict) for item in items):
                raise SlackApiError(
                    f"Slack {method} returned a non-object item in '{result_key}'"
                )

            collected.extend(items)
            metadata = response.get("response_metadata", {})
            if metadata is None:
                metadata = {}
            if not isinstance(metadata, dict):
                raise SlackApiError(
                    f"Slack {method} response_metadata must be an object"
                )
            next_cursor = metadata.get("next_cursor")
            if next_cursor in (None, ""):
                logger.info(
                    "Slack %s completed after %d page(s): %d records",
                    method,
                    page_number,
                    len(collected),
                )
                return collected
            if not isinstance(next_cursor, str):
                raise SlackApiError(
                    f"Slack {method} next_cursor must be a string"
                )
            if next_cursor in seen_cursors:
                raise SlackApiError(
                    f"Slack {method} returned a repeated pagination cursor"
                )
            seen_cursors.add(next_cursor)
            cursor = next_cursor

        raise RuntimeError(
            f"Slack {method} exceeded the configured maximum of {self.max_pages} pages"
        )

    @staticmethod
    def _parse_slack_timestamp(value: Any) -> datetime:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Slack message timestamp must be a non-empty string")
        try:
            timestamp = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid Slack message timestamp: {value!r}") from exc
        if not timestamp.is_finite() or timestamp <= 0:
            raise ValueError(f"Invalid Slack message timestamp: {value!r}")

        whole_seconds = int(timestamp)
        fractional = timestamp - Decimal(whole_seconds)
        microseconds = int(fractional * Decimal(1_000_000))
        return datetime.fromtimestamp(whole_seconds, tz=timezone.utc).replace(
            microsecond=microseconds
        )

    def _normalize_message(
        self,
        channel_id: str,
        message: dict[str, Any],
    ) -> ActivityEvent | None:
        """Convert a user-authored Slack message to a normalized event.

        System/bot messages and message subtypes without a user identity are
        skipped; they are not reliable indicators of developer activity.
        """
        if message.get("type", "message") != "message":
            return None

        subtype = message.get("subtype")
        # Only include ordinary user messages and user-authored file shares /
        # thread broadcasts. System subtypes (joins, edits, deletions, bot
        # messages, etc.) require separate actor/timestamp semantics.
        if subtype not in (None, "", "thread_broadcast", "file_share"):
            return None

        user_id = message.get("user")
        if not isinstance(user_id, str) or not user_id.strip():
            return None

        timestamp_value = message.get("ts")
        timestamp = self._parse_slack_timestamp(timestamp_value)
        message_ts = str(timestamp_value)
        thread_ts_value = message.get("thread_ts")
        thread_ts = str(thread_ts_value) if thread_ts_value else None
        is_thread_reply = bool(thread_ts and thread_ts != message_ts)

        reactions = message.get("reactions", [])
        reaction_count = 0
        if isinstance(reactions, list):
            for reaction in reactions:
                if isinstance(reaction, dict):
                    count = reaction.get("count", 0)
                    if isinstance(count, int) and not isinstance(count, bool) and count > 0:
                        reaction_count += count

        metadata: dict[str, Any] = {
            "channel_id": channel_id,
            "message_ts": message_ts,
            "channel_name": self.channel_names.get(channel_id),
            "reaction_count": reaction_count,
        }
        if thread_ts:
            metadata["thread_ts"] = thread_ts
        reply_count = message.get("reply_count")
        if isinstance(reply_count, int) and not isinstance(reply_count, bool):
            metadata["reply_count"] = reply_count
        if isinstance(subtype, str) and subtype:
            metadata["subtype"] = subtype
        client_msg_id = message.get("client_msg_id")
        if isinstance(client_msg_id, str) and client_msg_id:
            metadata["client_msg_id"] = client_msg_id

        mapped_user_id = self.user_id_map.get(user_id, user_id)
        if not isinstance(mapped_user_id, str) or not mapped_user_id.strip():
            raise ValueError(f"Invalid mapped Slack user ID for {user_id}")

        return ActivityEvent(
            event_id=f"slack:{channel_id}:{message_ts}",
            user_id=mapped_user_id,
            source=Source.SLACK,
            event_type=(
                "slack.message.thread_reply" if is_thread_reply
                else "slack.message.created"
            ),
            timestamp=timestamp,
            project_id=self.project_id,
            metadata=metadata,
        )

    def fetch_channel_events(self, channel_id: str) -> list[ActivityEvent]:
        if channel_id not in self.channel_ids:
            raise ValueError("Channel ID was not configured for this client")

        messages = self._fetch_cursor_pages(
            method="conversations.history",
            result_key="messages",
            base_params={"channel": channel_id, "limit": self.limit},
        )
        events_by_id: dict[str, ActivityEvent] = {}
        thread_roots: list[dict[str, Any]] = []

        for message in messages:
            event = self._normalize_message(channel_id, message)
            if event is not None:
                events_by_id[event.event_id] = event
            if self.include_thread_replies:
                reply_count = message.get("reply_count", 0)
                message_ts = message.get("ts")
                if (
                    isinstance(reply_count, int)
                    and not isinstance(reply_count, bool)
                    and reply_count > 0
                    and isinstance(message_ts, str)
                    and message.get("thread_ts") in (None, message_ts)
                ):
                    thread_roots.append(message)

        if self.include_thread_replies:
            for root in thread_roots:
                thread_messages = self._fetch_cursor_pages(
                    method="conversations.replies",
                    result_key="messages",
                    base_params={
                        "channel": channel_id,
                        "ts": root["ts"],
                        "limit": self.limit,
                    },
                )
                for message in thread_messages:
                    event = self._normalize_message(channel_id, message)
                    if event is not None:
                        events_by_id[event.event_id] = event

        return sorted(events_by_id.values(), key=lambda event: event.timestamp)

    def fetch_events(self) -> list[ActivityEvent]:
        events: list[ActivityEvent] = []
        for channel_id in self.channel_ids:
            logger.info("Starting Slack history extraction for channel %s", channel_id)
            channel_events = self.fetch_channel_events(channel_id)
            logger.info(
                "Slack channel %s extraction successful: %d events",
                channel_id,
                len(channel_events),
            )
            events.extend(channel_events)

        event_ids = [event.event_id for event in events]
        if len(event_ids) != len(set(event_ids)):
            raise ValueError("Duplicate Slack event IDs detected")
        return sorted(events, key=lambda event: (event.timestamp, event.event_id))

    def close(self) -> None:
        if self._owns_http_client:
            self.http.close()

    def __enter__(self) -> "SlackWorkspaceClient":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
