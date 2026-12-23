from __future__ import annotations

import argparse
import json
import logging

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ingestion.github.generator import generate_github_events
from ingestion.slack.generator import generate_slack_events
from ingestion.vscode.generator import generate_vscode_events

from ingestion.common.schema import ActivityEvent
from ingestion.common.source_client import (
    MockEventSourceClient,
    extract_all_events,
)
from ingestion.common.logging_config import configure_logging
from ingestion.common.validation import (
    validate_payload,
    validate_and_separate_events,
    write_quarantine_file,
)


logger = logging.getLogger("cognistream.runner")


GENERATORS = [
    ("github", generate_github_events),
    ("slack", generate_slack_events),
    ("vscode", generate_vscode_events),
]


def generate_all_events(
    count_per_source: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
    per_page: int = 10,
) -> list[ActivityEvent]:
    """Generate and extract events from all mock sources."""

    if count_per_source < 0:
        raise ValueError("count_per_source cannot be negative")

    if per_page < 1:
        raise ValueError("per_page must be positive")

    if end_time is None:
        end_time = datetime.now(timezone.utc)

    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise ValueError("end_time must be timezone-aware")

    end_time = end_time.astimezone(timezone.utc)

    all_events: list[ActivityEvent] = []

    for index, (source_name, generator) in enumerate(GENERATORS):
        logger.info("Starting %s event generation", source_name)

        try:
            generated_events = generator(
                count=count_per_source,
                seed=seed + index,
                project_id=project_id,
                end_time=end_time,
            )

            client = MockEventSourceClient(
                source=source_name,
                events=generated_events,
            )

            extracted_events = extract_all_events(
                client=client,
                per_page=per_page,
            )

            all_events.extend(extracted_events)

            logger.info(
                "%s extraction successful: %d events",
                source_name,
                len(extracted_events),
            )

        except Exception:
            logger.exception("%s ingestion failed", source_name)
            raise

    event_ids = [event.event_id for event in all_events]

    if len(event_ids) != len(set(event_ids)):
        raise ValueError("Duplicate event IDs detected")

    all_events.sort(key=lambda event: event.timestamp)

    logger.info(
        "Unified extraction completed: %d events",
        len(all_events),
    )

    return all_events


def build_unified_payload(
    events: list[ActivityEvent],
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Build the final unified dataset structure."""

    if generated_at is None:
        generated_at = datetime.now(timezone.utc)

    if generated_at.tzinfo is None or generated_at.utcoffset() is None:
        raise ValueError("generated_at must be timezone-aware")

    source_counts = Counter(
        event.source.value for event in events
    )

    return {
        "generated_at": (
            generated_at.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        ),
        "total_count": len(events),
        "source_counts": {
            source: source_counts.get(source, 0)
            for source, _ in GENERATORS
        },
        "events": [event.to_dict() for event in events],
    }


def run_ingestion(
    count_per_source: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    per_page: int = 10,
    output_path: str | Path = "data/generated/unified_events.json",
    end_time: datetime | None = None,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """
    Execute the complete ingestion pipeline.

    Designed to be called directly by Airflow or other Python modules.
    Returns a compact execution summary.
    """

    logger.info("CogniStream ingestion pipeline started")
    events = generate_all_events(
        count_per_source=count_per_source,
        seed=seed,
        project_id=project_id,
        end_time=end_time,
        per_page=per_page,
    )

    # Separate valid events from invalid records.
    event_dicts = [event.to_dict() for event in events]

    accepted_events, rejected_events = validate_and_separate_events(
        event_dicts
    )

    logger.info(
        "Ingestion validation completed: accepted=%d rejected=%d",
        len(accepted_events),
        len(rejected_events),
    )

    quarantine_path = write_quarantine_file(rejected_events)

    if quarantine_path:
        logger.warning(
            "%d invalid records moved to quarantine: %s",
            len(rejected_events),
            quarantine_path,
        )

    # Rebuild the final payload using accepted records only.
    accepted_activity_events = [
        ActivityEvent.from_dict(event)
        for event in accepted_events
    ]

    payload = build_unified_payload(
        accepted_activity_events,
        generated_at=generated_at,
    )

    validation_errors = validate_payload(payload)

    if validation_errors:
        for error in validation_errors:
            logger.error("Final payload validation error: %s", error)

        raise ValueError("Final unified dataset validation failed")

    logger.info(
        "Final payload validation successful: %d accepted events",
        payload["total_count"],
    )

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        json.dumps(payload, indent=4),
        encoding="utf-8",
    )

    summary = {
        "status": "success",
        "output_path": str(destination.resolve()),
        "total_count": payload["total_count"],
        "source_counts": payload["source_counts"],
        "generated_at": payload["generated_at"],
    }

    logger.info("Dataset saved successfully: %s", destination)
    logger.info("Source distribution: %s", payload["source_counts"])
    logger.info("CogniStream ingestion pipeline completed")

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run CogniStream unified data ingestion"
    )

    parser.add_argument("--count-per-source", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument("--per-page", type=int, default=10)

    parser.add_argument(
        "--output",
        default="data/generated/unified_events.json",
    )

    args = parser.parse_args()

    configure_logging()

    try:
        summary = run_ingestion(
            count_per_source=args.count_per_source,
            seed=args.seed,
            project_id=args.project_id,
            per_page=args.per_page,
            output_path=args.output,
        )

        logger.info("Execution summary: %s", summary)

    except (ValueError, OSError):
        logger.exception("Ingestion pipeline failed")
        raise SystemExit(1)


if __name__ == "__main__":
    main()