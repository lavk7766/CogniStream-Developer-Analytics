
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

WORKSPACES = [
    ("WS001", "cognistream-api"),
    ("WS002", "cognistream-dashboard"),
    ("WS003", "cognistream-data"),
]

FILES = [
    ("src/main.py", "Python", ".py"),
    ("src/api/routes.py", "Python", ".py"),
    ("src/data/processor.py", "Python", ".py"),
    ("src/components/Dashboard.jsx", "JavaScript", ".jsx"),
    ("src/components/KpiCard.jsx", "JavaScript", ".jsx"),
    ("src/styles/dashboard.css", "CSS", ".css"),
    ("tests/test_ingestion.py", "Python", ".py"),
]

EVENT_TYPES = [
    "vscode.workspace.opened",
    "vscode.file.opened",
    "vscode.file.edited",
    "vscode.file.saved",
    "vscode.terminal.command_executed",
    "vscode.debug.session_started",
    "vscode.debug.session_ended",
    "vscode.window.focused",
    "vscode.window.blurred",
    "vscode.workspace.closed",
]

EVENT_WEIGHTS = [5, 18, 24, 20, 8, 5, 4, 7, 5, 4]


def generate_vscode_metadata(
    event_type: str,
    rng: random.Random,
    session_id: str,
) -> dict[str, Any]:
    """Generate metadata specific to VS Code activities."""

    workspace_id, workspace_name = rng.choice(WORKSPACES)

    metadata = {
        "workspace_id": workspace_id,
        "workspace_name": workspace_name,
        "session_id": session_id,
    }

    if event_type == "vscode.workspace.opened":
        metadata.update({
            "root_folder": ".",
        })

    elif event_type in {
        "vscode.file.opened",
        "vscode.file.edited",
        "vscode.file.saved",
    }:
        file_path, language, extension = rng.choice(FILES)

        metadata.update({
            "file_path": file_path,
            "language": language,
            "file_extension": extension,
        })

        if event_type == "vscode.file.edited":
            metadata.update({
                "lines_added": rng.randint(1, 100),
                "lines_deleted": rng.randint(0, 50),
                "editing_duration_seconds": rng.randint(5, 900),
            })

        elif event_type == "vscode.file.saved":
            metadata.update({
                "lines_changed": rng.randint(1, 100),
                "save_reason": rng.choice(["manual", "auto"]),
            })

    elif event_type == "vscode.terminal.command_executed":
        metadata.update({
            "terminal_type": rng.choice(["PowerShell", "bash"]),
            "command_category": rng.choice([
                "git",
                "test",
                "build",
                "package",
                "environment",
            ]),
            "execution_duration_ms": rng.randint(100, 30000),
            "exit_code": rng.choice([0, 0, 0, 1]),
        })

    elif event_type in {
        "vscode.debug.session_started",
        "vscode.debug.session_ended",
    }:
        file_path, language, _ = rng.choice(FILES)

        metadata.update({
            "debugger": rng.choice(["Python Debugger", "Node.js"]),
            "file_path": file_path,
            "language": language,
        })

        if event_type == "vscode.debug.session_ended":
            metadata.update({
                "duration_seconds": rng.randint(10, 1800),
                "outcome": rng.choice(["completed", "stopped"]),
            })

    elif event_type in {
        "vscode.window.focused",
        "vscode.window.blurred",
    }:
        metadata.update({
            "idle_gap_seconds": rng.randint(0, 600),
        })

    elif event_type == "vscode.workspace.closed":
        metadata.update({
            "active_duration_seconds": rng.randint(300, 14400),
        })

    else:
        raise ValueError(f"Unsupported VS Code event: {event_type}")

    return metadata


def generate_vscode_events(
    count: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
) -> list[ActivityEvent]:
    """Generate normalized synthetic VS Code activity events."""

    if count < 0:
        raise ValueError("count cannot be negative")

    if end_time is None:
        end_time = datetime.now(timezone.utc)

    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise ValueError("end_time must be timezone-aware")

    end_time = end_time.astimezone(timezone.utc)

    rng = random.Random(seed)
    session_ids = [
        f"session_{index:03d}"
        for index in range(1, 11)
    ]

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

        session_id = rng.choice(session_ids)

        event = ActivityEvent(
            event_id=str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"cognistream:vscode:{seed}:{index}",
                )
            ),
            user_id=rng.choice(DEVELOPERS),
            source=Source.VSCODE,
            event_type=event_type,
            timestamp=timestamp,
            project_id=project_id,
            metadata=generate_vscode_metadata(
                event_type,
                rng,
                session_id,
            ),
        )

        events.append(event)

    return sorted(events, key=lambda event: event.timestamp)


def build_mock_api_response(
    events: list[ActivityEvent],
    page: int = 1,
    per_page: int = 100,
) -> dict[str, Any]:
    """Create a paginated normalized VS Code mock response."""

    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be positive")

    start = (page - 1) * per_page
    end = start + per_page

    return {
        "source": "vscode",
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
        description="Generate CogniStream VS Code mock events"
    )

    parser.add_argument("--count", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument(
        "--output",
        default="data/generated/vscode_events.json",
    )

    args = parser.parse_args()

    events = generate_vscode_events(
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

    print(f"Generated {len(events)} VS Code events.")
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
