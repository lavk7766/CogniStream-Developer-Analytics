
from __future__ import annotations

import argparse
import json

from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from ingestion.common.schema import Source


REQUIRED_FIELDS = [
    "event_id",
    "user_id",
    "source",
    "event_type",
    "timestamp",
    "project_id",
    "metadata",
]

SUPPORTED_SOURCES = {source.value for source in Source}


def validate_event(event: Any, index: int = 0) -> list[str]:
    """Validate one normalized developer activity event."""

    errors = []
    prefix = f"Event {index}"

    if not isinstance(event, dict):
        return [f"{prefix}: event must be a dictionary"]

    for field in REQUIRED_FIELDS:
        if field not in event:
            errors.append(f"{prefix}: missing field '{field}'")

    for field in [
        "event_id",
        "user_id",
        "source",
        "event_type",
        "timestamp",
        "project_id",
    ]:
        value = event.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(
                f"{prefix}: '{field}' must be a non-empty string"
            )

    source = event.get("source")
    event_type = event.get("event_type")

    if isinstance(source, str) and source.strip():
        if source not in SUPPORTED_SOURCES:
            errors.append(
                f"{prefix}: unsupported source '{source}'"
            )
        elif (
            isinstance(event_type, str)
            and event_type.strip()
            and not event_type.startswith(f"{source}.")
        ):
            errors.append(
                f"{prefix}: event_type does not match source"
            )

    timestamp = event.get("timestamp")

    if isinstance(timestamp, str) and timestamp.strip():
        try:
            parsed = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

            if parsed.tzinfo is None or parsed.utcoffset() is None:
                errors.append(
                    f"{prefix}: timestamp must include timezone"
                )

        except ValueError:
            errors.append(
                f"{prefix}: invalid ISO 8601 timestamp"
            )

    metadata = event.get("metadata")

    if "metadata" in event and not isinstance(metadata, dict):
        errors.append(
            f"{prefix}: metadata must be a dictionary"
        )

    return errors


def validate_and_separate_events(
    events: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Separate valid events from invalid events.

    Returns:
        accepted_events: Events that passed validation.
        rejected_events: Original events with validation reasons.
    """

    accepted_events = []
    rejected_events = []

    if not isinstance(events, list):
        return [], [{
            "record_index": None,
            "original_record": events,
            "rejection_reasons": ["Events must be provided as a list"],
            "status": "rejected",
        }]

    seen_event_ids = set()

    for index, event in enumerate(events):
        errors = validate_event(event, index)

        # Reject duplicate IDs within this ingestion batch.
        if isinstance(event, dict):
            event_id = event.get("event_id")

            if isinstance(event_id, str) and event_id.strip():
                if event_id in seen_event_ids:
                    errors.append(
                        f"Event {index}: duplicate event_id '{event_id}'"
                    )
                else:
                    seen_event_ids.add(event_id)

        if errors:
            rejected_events.append({
                "record_index": index,
                "original_record": event,
                "rejection_reasons": errors,
                "status": "rejected",
            })
        else:
            accepted_events.append(event)

    return accepted_events, rejected_events


def write_quarantine_file(
    rejected_events: list[dict[str, Any]],
    output_path: str | Path = "data/quarantine/rejected_events.json",
) -> str | None:
    """Save rejected records and their reasons in a quarantine JSON file."""

    if not rejected_events:
        return None

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    existing_records = []

    # Preserve earlier rejected records when adding a new batch.
    if destination.exists():
        try:
            existing_records = json.loads(
                destination.read_text(encoding="utf-8")
            )

            if not isinstance(existing_records, list):
                raise ValueError("Existing quarantine file must contain a list")

        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(
                f"Cannot safely read existing quarantine file: {exc}"
            ) from exc

    existing_records.extend(rejected_events)

    temporary_path = destination.with_suffix(
        destination.suffix + ".tmp"
    )

    temporary_path.write_text(
        json.dumps(existing_records, indent=4, default=str),
        encoding="utf-8",
    )

    temporary_path.replace(destination)

    return str(destination.resolve())


def validate_payload(payload: Any) -> list[str]:
    """Validate the complete unified ingestion payload."""

    errors = []

    if not isinstance(payload, dict):
        return ["Payload must be a dictionary"]

    for field in [
        "generated_at",
        "total_count",
        "source_counts",
        "events",
    ]:
        if field not in payload:
            errors.append(f"Missing payload field '{field}'")

    if errors:
        return errors

    generated_at = payload["generated_at"]

    if not isinstance(generated_at, str):
        errors.append("generated_at must be a string")
    else:
        try:
            parsed = datetime.fromisoformat(
                generated_at.replace("Z", "+00:00")
            )

            if parsed.tzinfo is None or parsed.utcoffset() is None:
                errors.append(
                    "generated_at must include timezone"
                )

        except ValueError:
            errors.append("generated_at is invalid")

    events = payload["events"]

    if not isinstance(events, list):
        return errors + ["events must be a list"]

    total_count = payload["total_count"]

    if (
        not isinstance(total_count, int)
        or isinstance(total_count, bool)
        or total_count < 0
    ):
        errors.append("total_count must be a non-negative integer")
    elif total_count != len(events):
        errors.append(
            f"total_count mismatch: expected {total_count}, "
            f"found {len(events)}"
        )

    event_ids = []
    actual_source_counts = Counter()

    for index, event in enumerate(events):
        errors.extend(validate_event(event, index))

        if isinstance(event, dict):
            event_id = event.get("event_id")

            if isinstance(event_id, str) and event_id.strip():
                event_ids.append(event_id)

            source = event.get("source")

            if isinstance(source, str) and source in SUPPORTED_SOURCES:
                actual_source_counts[source] += 1

    if len(event_ids) != len(set(event_ids)):
        errors.append("Duplicate event IDs detected")

    source_counts = payload["source_counts"]

    if not isinstance(source_counts, dict):
        errors.append("source_counts must be a dictionary")
    else:
        for source in source_counts:
            if source not in SUPPORTED_SOURCES:
                errors.append(
                    f"Unsupported source count '{source}'"
                )

        for source in SUPPORTED_SOURCES:
            expected = source_counts.get(source)

            if (
                not isinstance(expected, int)
                or isinstance(expected, bool)
                or expected < 0
            ):
                errors.append(
                    f"Invalid count for source '{source}'"
                )
            elif expected != actual_source_counts[source]:
                errors.append(
                    f"Source count mismatch for '{source}': "
                    f"expected {expected}, "
                    f"found {actual_source_counts[source]}"
                )

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate CogniStream unified event data"
    )

    parser.add_argument(
        "file",
        help="Path to unified JSON dataset",
    )

    args = parser.parse_args()
    file_path = Path(args.file)

    if not file_path.is_file():
        parser.error(f"File not found: {file_path}")

    try:
        payload = json.loads(
            file_path.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"Invalid JSON: {exc}")
        raise SystemExit(1)

    errors = validate_payload(payload)

    if errors:
        print("Validation failed:")

        for error in errors:
            print(f"- {error}")

        raise SystemExit(1)

    print("Validation passed!")
    print(f"Total events: {payload['total_count']}")
    print(f"Source counts: {payload['source_counts']}")


if __name__ == "__main__":
    main()
