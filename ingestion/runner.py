from __future__ import annotations

import argparse
import json
import logging
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from ingestion.github.generator import generate_github_events
from ingestion.github.client import GitHubRepositoryClient
from ingestion.slack.generator import generate_slack_events
from ingestion.slack.client import SlackWorkspaceClient
from ingestion.vscode.generator import generate_vscode_events
from ingestion.common.schema import ActivityEvent
from ingestion.common.source_client import (
    MockEventSourceClient,
    extract_all_events,
)
from ingestion.common.logging_config import configure_logging
from ingestion.common.validation import validate_payload

logger = logging.getLogger("cognistream.runner")

GENERATORS = [
    ("github", generate_github_events),
    ("slack", generate_slack_events),
    ("vscode", generate_vscode_events),
]


def fetch_live_github_events(
    owner: str,
    repo: str,
    token: str | None = None,
    project_id: str = "COGNI-CORE",
    per_page: int = 10,
    max_pages: int = 20,
) -> list[ActivityEvent]:
    """Fetch real GitHub repository activity using the live API client."""
    logger.info("Starting live GitHub ingestion: %s/%s", owner, repo)
    try:
        with GitHubRepositoryClient(
            owner=owner,
            repo=repo,
            token=token,
            project_id=project_id,
            per_page=per_page,
            max_pages=max_pages,
        ) as client:
            events = client.fetch_events()

        if not isinstance(events, list):
            raise ValueError("GitHub client must return a list of events")
        for event in events:
            if not isinstance(event, ActivityEvent):
                raise ValueError("GitHub client returned an invalid event object")
            if event.source.value != "github":
                raise ValueError("GitHub client returned an event from another source")

        logger.info("Live GitHub extraction completed: %d events", len(events))
        return events
    except Exception:
        logger.exception("Live GitHub ingestion failed")
        raise


def fetch_live_slack_events(
    token: str,
    channel_ids: Sequence[str],
    project_id: str | None = None,
    per_page: int = 100,
    max_pages: int = 100,
    include_thread_replies: bool = False,
) -> list[ActivityEvent]:
    """Fetch live Slack conversation history using the Slack Web API."""
    logger.info("Starting live Slack ingestion for %d channel(s)", len(channel_ids))
    try:
        with SlackWorkspaceClient(
            token=token,
            channel_ids=channel_ids,
            project_id=project_id,
            limit=per_page,
            max_pages=max_pages,
            include_thread_replies=include_thread_replies,
        ) as client:
            events = client.fetch_events()

        if not isinstance(events, list):
            raise ValueError("Slack client must return a list of events")
        for event in events:
            if not isinstance(event, ActivityEvent):
                raise ValueError("Slack client returned an invalid event object")
            if event.source.value != "slack":
                raise ValueError("Slack client returned an event from another source")

        logger.info("Live Slack extraction completed: %d events", len(events))
        return events
    except Exception:
        logger.exception("Live Slack ingestion failed")
        raise


def generate_all_events(
    count_per_source: int = 25,
    seed: int = 42,
    project_id: str = "COGNI-CORE",
    end_time: datetime | None = None,
    per_page: int = 10,
    github_mode: str = "mock",
    github_owner: str | None = None,
    github_repo: str | None = None,
    github_token: str | None = None,
    github_max_pages: int = 20,
    slack_mode: str = "mock",
    slack_token: str | None = None,
    slack_channel_ids: Sequence[str] | None = None,
    slack_max_pages: int = 100,
    slack_include_thread_replies: bool = False,
) -> list[ActivityEvent]:
    """Generate or extract events from all configured sources."""
    if count_per_source < 0:
        raise ValueError("count_per_source cannot be negative")
    if per_page < 1:
        raise ValueError("per_page must be positive")
    if github_mode not in {"mock", "live"}:
        raise ValueError("github_mode must be 'mock' or 'live'")
    if slack_mode not in {"mock", "live"}:
        raise ValueError("slack_mode must be 'mock' or 'live'")

    if github_mode == "live":
        if not isinstance(github_owner, str) or not github_owner.strip() or not isinstance(github_repo, str) or not github_repo.strip():
            raise ValueError("GitHub owner and repository are required in live mode")
        if per_page > 100:
            raise ValueError("GitHub per_page cannot exceed 100")
        if github_max_pages < 1:
            raise ValueError("github_max_pages must be positive")

    if slack_mode == "live":
        if not isinstance(slack_token, str) or not slack_token.strip():
            raise ValueError("SLACK_BOT_TOKEN is required in live mode")
        if not slack_channel_ids:
            raise ValueError("At least one Slack channel ID is required in live mode")
        if per_page > 999:
            raise ValueError("Slack per_page cannot exceed 999")
        if slack_max_pages < 1:
            raise ValueError("slack_max_pages must be positive")

    if end_time is None:
        end_time = datetime.now(timezone.utc)
    if end_time.tzinfo is None or end_time.utcoffset() is None:
        raise ValueError("end_time must be timezone-aware")
    end_time = end_time.astimezone(timezone.utc)

    all_events: list[ActivityEvent] = []
    for index, (source_name, generator) in enumerate(GENERATORS):
        logger.info("Starting %s ingestion", source_name)
        try:
            if source_name == "github" and github_mode == "live":
                extracted_events = fetch_live_github_events(
                    owner=github_owner,
                    repo=github_repo,
                    token=github_token,
                    project_id=project_id,
                    per_page=per_page,
                    max_pages=github_max_pages,
                )
            elif source_name == "slack" and slack_mode == "live":
                extracted_events = fetch_live_slack_events(
                    token=slack_token,
                    channel_ids=slack_channel_ids,
                    project_id=project_id,
                    per_page=per_page,
                    max_pages=slack_max_pages,
                    include_thread_replies=slack_include_thread_replies,
                )
            else:
                generated_events = generator(
                    count=count_per_source,
                    seed=seed + index,
                    project_id=project_id,
                    end_time=end_time,
                )
                client = MockEventSourceClient(source=source_name, events=generated_events)
                extracted_events = extract_all_events(client=client, per_page=per_page)

            all_events.extend(extracted_events)
            logger.info("%s extraction successful: %d events", source_name, len(extracted_events))
        except Exception:
            logger.exception("%s ingestion failed", source_name)
            raise

    event_ids = [event.event_id for event in all_events]
    if len(event_ids) != len(set(event_ids)):
        raise ValueError("Duplicate event IDs detected")
    all_events.sort(key=lambda event: (event.timestamp, event.event_id))
    logger.info("Unified extraction completed: %d events", len(all_events))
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
    source_counts = Counter(event.source.value for event in events)
    return {
        "generated_at": generated_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_count": len(events),
        "source_counts": {source: source_counts.get(source, 0) for source, _ in GENERATORS},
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
    github_mode: str = "mock",
    github_owner: str | None = None,
    github_repo: str | None = None,
    github_token: str | None = None,
    github_max_pages: int = 20,
    slack_mode: str = "mock",
    slack_token: str | None = None,
    slack_channel_ids: Sequence[str] | None = None,
    slack_max_pages: int = 100,
    slack_include_thread_replies: bool = False,
) -> dict[str, Any]:
    """Execute the complete ingestion pipeline."""
    logger.info("CogniStream ingestion pipeline started")
    events = generate_all_events(
        count_per_source=count_per_source,
        seed=seed,
        project_id=project_id,
        end_time=end_time,
        per_page=per_page,
        github_mode=github_mode,
        github_owner=github_owner,
        github_repo=github_repo,
        github_token=github_token,
        github_max_pages=github_max_pages,
        slack_mode=slack_mode,
        slack_token=slack_token,
        slack_channel_ids=slack_channel_ids,
        slack_max_pages=slack_max_pages,
        slack_include_thread_replies=slack_include_thread_replies,
    )
    payload = build_unified_payload(events, generated_at=generated_at)
    validation_errors = validate_payload(payload)
    if validation_errors:
        for error in validation_errors:
            logger.error("Validation error: %s", error)
        raise ValueError("Unified dataset validation failed")
    logger.info("Unified dataset validation successful")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=4), encoding="utf-8")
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


def _parse_csv_values(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CogniStream unified data ingestion")
    parser.add_argument("--count-per-source", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project-id", default="COGNI-CORE")
    parser.add_argument("--per-page", type=int, default=10)
    parser.add_argument("--github-mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--github-owner", default=os.getenv("GITHUB_OWNER"))
    parser.add_argument("--github-repo", default=os.getenv("GITHUB_REPO"))
    parser.add_argument("--github-max-pages", type=int, default=20)
    parser.add_argument("--slack-mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--slack-channel-ids", default=os.getenv("SLACK_CHANNEL_IDS", ""))
    parser.add_argument("--slack-max-pages", type=int, default=100)
    parser.add_argument("--slack-include-thread-replies", action="store_true")
    parser.add_argument("--output", default="data/generated/unified_events.json")
    args = parser.parse_args()

    configure_logging()
    try:
        summary = run_ingestion(
            count_per_source=args.count_per_source,
            seed=args.seed,
            project_id=args.project_id,
            per_page=args.per_page,
            output_path=args.output,
            github_mode=args.github_mode,
            github_owner=args.github_owner,
            github_repo=args.github_repo,
            github_token=os.getenv("GITHUB_TOKEN"),
            github_max_pages=args.github_max_pages,
            slack_mode=args.slack_mode,
            slack_token=os.getenv("SLACK_BOT_TOKEN"),
            slack_channel_ids=_parse_csv_values(args.slack_channel_ids),
            slack_max_pages=args.slack_max_pages,
            slack_include_thread_replies=args.slack_include_thread_replies,
        )
        logger.info("Execution summary: %s", summary)
    except Exception:
        logger.exception("Ingestion pipeline failed")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
