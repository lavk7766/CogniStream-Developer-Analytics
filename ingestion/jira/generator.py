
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

EVENT_TYPES = [
    "jira.issue.created",
    "jira.issue.updated",
    "jira.issue.assigned",
    "jira.issue.commented",
    "jira.issue.status_changed",
    "jira.worklog.logged",
    "jira.sprint.completed",
]

EVENT_WEIGHTS = [20, 18, 15, 12, 18, 12, 5]

ISSUE_TYPES = ["Bug", "Task", "Story", "Epic"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]

STATUSES = [
    "To Do",
    "In Progress",
    "In Review",
    "Blocked",
    "Done",
]


def generate_jira_metadata(
    event_type: str,
    rng: random.Random,
) -> dict[str, Any]:
    """Generate metadata relevant to each Jira activity."""

    issue_key = f"COG-{rng.randint(100, 499)}"

    if event_type == "jira.issue.created":
        return {
            "issue_key": issue_key,
            "issue_type": rng.choice(ISSUE_TYPES),
            "priority": rng.choice(PRIORITIES),
        }

    if event_type == "jira.issue.updated":
        possible_fields = [
            "summary",
            "description",
            "priority",
            "labels",
            "assignee",
            "due_date",
        ]

        return {
            "issue_key": issue_key,
            "changed_fields": rng.sample(
                possible_fields,
                k=rng.randint(1, 3),
            ),
        }

    if event_type == "jira.issue.assigned":
        return {
            "issue_key": issue_key,
            "assignee_user_id": rng.choice(DEVELOPERS),
        }

    if event_type == "jira.issue.commented":
        return {
            "issue_key": issue_key,
            "comment_length": rng.randint(20, 600),
        }

    if event_type == "jira.issue.status_changed":
        from_status = rng.choice(STATUSES)
        available_statuses = [
            status for status in STATUSES
            if status != from_status
        ]

        return {
            "issue_key": issue_key,
            "from_status": from_status,
            "to_status": rng.choice(available_statuses),
        }

    if event_type == "jira.worklog.logged":
        return {
            "issue_key": issue_key,
            "time_spent_minutes": rng.choice(
                [15, 30, 45, 60, 90, 120, 180, 240]
            ),
        }

    if event_type == "jira.sprint.completed":
        return {
            "sprint_id": f"SPRINT-{rng.randint(1, 15)}",
            "completed_issue_count": rng.randint(1, 20),
        }

    raise ValueError(f"Unsupported Jira event: {event_type}")


def generate_jira_events(
    count: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
) -> list[ActivityEvent]:
    """Generate normalized synthetic Jira activity events."""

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
                    f"cognistream:jira:{seed}:{index}",
                )
            ),
            user_id=rng.choice(DEVELOPERS),
            source=Source.JIRA,
            event_type=event_type,
            timestamp=timestamp,
            project_id=project_id,
            metadata=generate_jira_metadata(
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
    """Create a paginated normalized Jira mock response."""

    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be positive")

    start = (page - 1) * per_page
    end = start + per_page

    return {
        "source": "jira",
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
        description="Generate CogniStream Jira mock events"
    )

    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument(
        "--output",
        default="data/generated/jira_events.json",
    )

    args = parser.parse_args()

    events = generate_jira_events(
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

    print(f"Generated {len(events)} Jira events.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
