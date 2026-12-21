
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

REPOSITORIES = [
    "cognistream-api",
    "cognistream-dashboard",
    "cognistream-data",
]

BRANCHES = [
    "main",
    "develop",
    "feature/event-ingestion",
    "feature/dashboard",
    "bugfix/validation",
]

EVENT_TYPES = [
    "github.commit.created",
    "github.push.created",
    "github.issue.opened",
    "github.issue.comment_created",
    "github.pull_request.opened",
    "github.pull_request.merged",
    "github.pull_request.review_submitted",
    "github.branch.created",
]

EVENT_WEIGHTS = [25, 15, 10, 12, 12, 8, 13, 5]


def generate_github_metadata(
    event_type: str,
    rng: random.Random,
) -> dict[str, Any]:
    """Generate metadata appropriate to each GitHub activity type."""

    repository = rng.choice(REPOSITORIES)
    branch = rng.choice(BRANCHES)

    if event_type == "github.commit.created":
        return {
            "repository": repository,
            "branch": branch,
            "commit_sha": f"{rng.getrandbits(48):012x}",
            "files_changed": rng.randint(1, 12),
            "insertions": rng.randint(1, 300),
            "deletions": rng.randint(0, 150),
        }

    if event_type == "github.push.created":
        return {
            "repository": repository,
            "branch": branch,
            "commits_count": rng.randint(1, 5),
        }

    if event_type == "github.issue.opened":
        return {
            "repository": repository,
            "issue_number": rng.randint(10, 300),
            "labels": rng.sample(
                ["bug", "enhancement", "documentation", "priority:high"],
                k=rng.randint(1, 2),
            ),
        }

    if event_type == "github.issue.comment_created":
        return {
            "repository": repository,
            "issue_number": rng.randint(10, 300),
            "comment_length": rng.randint(30, 500),
        }

    if event_type == "github.pull_request.opened":
        source_branch = rng.choice(BRANCHES[2:])
        return {
            "repository": repository,
            "pull_request_number": rng.randint(10, 200),
            "source_branch": source_branch,
            "target_branch": "develop",
        }

    if event_type == "github.pull_request.merged":
        return {
            "repository": repository,
            "pull_request_number": rng.randint(10, 200),
            "source_branch": branch,
            "target_branch": "develop",
            "additions": rng.randint(1, 400),
            "deletions": rng.randint(0, 200),
        }

    if event_type == "github.pull_request.review_submitted":
        return {
            "repository": repository,
            "pull_request_number": rng.randint(10, 200),
            "review_state": rng.choice(
                ["approved", "commented", "changes_requested"]
            ),
        }

    if event_type == "github.branch.created":
        return {
            "repository": repository,
            "branch": rng.choice(BRANCHES[2:]),
            "base_branch": "develop",
        }

    raise ValueError(f"Unsupported GitHub event: {event_type}")


def generate_github_events(
    count: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
) -> list[ActivityEvent]:
    """Generate normalized synthetic GitHub activity events."""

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

        # Generate activity timestamps across the previous seven days.
        days_ago = rng.randint(0, 6)
        hour = rng.randint(8, 18)
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)

        timestamp = (
            end_time - timedelta(days=days_ago)
        ).replace(
            hour=hour,
            minute=minute,
            second=second,
            microsecond=0,
        )

        if timestamp > end_time:
            timestamp = end_time

        event = ActivityEvent(
            event_id=str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"cognistream:github:{seed}:{index}",
                )
            ),
            user_id=rng.choice(DEVELOPERS),
            source=Source.GITHUB,
            event_type=event_type,
            timestamp=timestamp,
            project_id=project_id,
            metadata=generate_github_metadata(event_type, rng),
        )

        events.append(event)

    return sorted(events, key=lambda event: event.timestamp)


def build_mock_api_response(
    events: list[ActivityEvent],
    page: int = 1,
    per_page: int = 100,
) -> dict[str, Any]:
    """Build a paginated mock API response with normalized events."""

    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be positive")

    start = (page - 1) * per_page
    end = start + per_page

    return {
        "source": "github",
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
        description="Generate CogniStream GitHub mock events"
    )

    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument(
        "--output",
        default="data/generated/github_events.json",
    )

    args = parser.parse_args()

    events = generate_github_events(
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

    print(f"Generated {len(events)} GitHub events.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
