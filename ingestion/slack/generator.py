
from __future__ import annotations

import argparse
import json
import random
import uuid

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ingestion.common.schema import ActivityEvent, Source


DEVELOPERS = [
    "dev_001",
    "dev_002",
    "dev_003",
    "dev_004",
    "dev_005",
]

CHANNELS = [
    ("CH001", "general"),
    ("CH002", "development"),
    ("CH003", "backend"),
    ("CH004", "frontend"),
    ("CH005", "data-engineering"),
]

EVENT_TYPES = [
    "slack.message.posted",
    "slack.thread.reply_posted",
    "slack.reaction.added",
    "slack.channel.joined",
    "slack.message.edited",
    "slack.message.deleted",
]

EVENT_WEIGHTS = [45, 25, 12, 5, 10, 3]

EMOJIS = ["thumbsup", "eyes", "rocket", "check", "heart"]


def generate_slack_metadata(
    event_type: str,
    rng: random.Random,
) -> dict[str, Any]:
    """Generate metadata specific to Slack activities."""

    channel_id, channel_name = rng.choice(CHANNELS)

    if event_type == "slack.message.posted":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "message_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "message_length": rng.randint(20, 400),
            "mentions_count": rng.randint(0, 3),
            "thread_reply_count": rng.randint(0, 5),
        }

    if event_type == "slack.thread.reply_posted":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "message_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "parent_message_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "message_length": rng.randint(15, 250),
            "mentions_count": rng.randint(0, 2),
        }

    if event_type == "slack.reaction.added":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "message_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "emoji": rng.choice(EMOJIS),
            "reaction_count": rng.randint(1, 10),
        }

    if event_type == "slack.channel.joined":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
        }

    if event_type == "slack.message.edited":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "message_id": str(uuid.UUID(int=rng.getrandbits(128))),
            "edit_count": rng.randint(1, 4),
            "message_length": rng.randint(20, 300),
        }

    if event_type == "slack.message.deleted":
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "message_id": str(uuid.UUID(int=rng.getrandbits(128))),
        }

    raise ValueError(f"Unsupported Slack event: {event_type}")


def generate_slack_events(
    count: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
) -> list[ActivityEvent]:
    """Generate normalized synthetic Slack activity events."""

    if count < 0:
        raise ValueError("count cannot be negative")

    if end_time is None:
        end_time = datetime.now(timezone.utc)

    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise ValueError("end_time must be timezone-aware")

    end_time = end_time.astimezone(timezone.utc)

    rng = random.Random(seed)
    events = []

    for index in range(count):
        event_type = rng.choices(
            EVENT_TYPES,
            weights=EVENT_WEIGHTS,
            k=1,
        )[0]

        days_ago = rng.randint(0, 6)

        timestamp = (
            end_time - timedelta(days=days_ago)
        ).replace(
            hour=rng.randint(8, 18),
            minute=rng.randint(0, 59),
            second=rng.randint(0, 59),
            microsecond=0,
        )

        if timestamp > end_time:
            timestamp = end_time

        event = ActivityEvent(
            event_id=str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"cognistream:slack:{seed}:{index}",
                )
            ),
            user_id=rng.choice(DEVELOPERS),
            source=Source.SLACK,
            event_type=event_type,
            timestamp=timestamp,
            project_id=project_id,
            metadata=generate_slack_metadata(
                event_type,
                rng,
            ),
        )

        events.append(event)

    return sorted(events, key=lambda event: event.timestamp)


def build_mock_api_response(
    events: list[ActivityEvent],
    page: int = 1,
    per_page: int = 100,
) -> dict[str, Any]:
    """Create a paginated normalized Slack mock response."""

    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be positive")

    start = (page - 1) * per_page
    end = start + per_page

    return {
        "source": "slack",
        "page": page,
        "per_page": per_page,
        "total_count": len(events),
        "has_next_page": end < len(events),
        "events": [
            event.to_dict()
            for event in events[start:end]
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate CogniStream Slack mock events"
    )

    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument(
        "--output",
        default="data/generated/slack_events.json",
    )

    args = parser.parse_args()

    events = generate_slack_events(
        count=args.count,
        seed=args.seed,
        project_id=args.project_id,
    )

    response = build_mock_api_response(events)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    output_path.write_text(
        json.dumps(response, indent=4),
        encoding="utf-8",
    )

    print(f"Generated {len(events)} Slack events.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
