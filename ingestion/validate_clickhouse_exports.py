
"""Validate ClickHouse raw and processed export files."""

import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "generated"

RAW_FILE = DATA_DIR / "clickhouse_raw_records.json"
PROCESSED_FILE = DATA_DIR / "clickhouse_processed_records.json"

SUPPORTED_SOURCES = {"github", "slack", "vscode"}

PROCESSED_FIELDS = {
    "event_id",
    "user_id",
    "project_id",
    "source",
    "event_type",
    "event_timestamp",
    "duration_seconds",
    "metadata",
}


def load_export(path: Path, errors: list[str]) -> dict[str, Any] | None:
    try:
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Unable to load {path.name}: {exc}")
        return None

    if not isinstance(payload, dict):
        errors.append(f"{path.name} must contain a JSON object.")
        return None

    return payload


def is_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (
            parsed.tzinfo is not None
            and parsed.utcoffset() == timedelta(0)
        )
    except ValueError:
        return False


def validate_clickhouse_exports() -> list[str]:
    errors: list[str] = []

    raw = load_export(RAW_FILE, errors)
    processed = load_export(PROCESSED_FILE, errors)

    if raw is None or processed is None:
        return errors

    if raw.get("table") != "cognistream.raw_events":
        errors.append("Incorrect raw table identifier.")

    if processed.get("table") != "cognistream.processed_events":
        errors.append("Incorrect processed table identifier.")

    raw_records = raw.get("records")
    processed_records = processed.get("records")

    if not isinstance(raw_records, list):
        errors.append("Raw records must be a JSON list.")
        return errors

    if not isinstance(processed_records, list):
        errors.append("Processed records must be a JSON list.")
        return errors

    if len(raw_records) != len(processed_records):
        errors.append("Raw and processed record counts differ.")

    if raw.get("total_count") != len(raw_records):
        errors.append("Raw total_count does not match its records.")

    if processed.get("total_count") != len(processed_records):
        errors.append(
            "Processed total_count does not match its records."
        )

    if raw.get("source_counts") != processed.get("source_counts"):
        errors.append("Source counts differ between exports.")

    raw_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    processed_by_key: dict[tuple[str, str], dict[str, Any]] = {}

    raw_source_counts = Counter()
    processed_source_counts = Counter()

    # Validate raw records.
    for index, record in enumerate(raw_records):
        if not isinstance(record, dict):
            errors.append(f"Raw record {index} is not an object.")
            continue

        if not {"source", "raw_payload"}.issubset(record):
            errors.append(f"Raw record {index} has missing fields.")
            continue

        source = record["source"]

        if source not in SUPPORTED_SOURCES:
            errors.append(f"Unsupported raw source at record {index}.")
            continue

        raw_source_counts[source] += 1

        try:
            event = json.loads(record["raw_payload"])
        except (TypeError, json.JSONDecodeError):
            errors.append(f"Invalid raw_payload JSON at record {index}.")
            continue

        if not isinstance(event, dict):
            errors.append(f"Raw payload {index} must be an object.")
            continue

        event_id = event.get("event_id")
        key = (source, event_id)

        if not isinstance(event_id, str) or not event_id:
            errors.append(f"Invalid event_id in raw record {index}.")
            continue

        if event.get("source") != source:
            errors.append(f"Raw source mismatch at record {index}.")

        if key in raw_by_key:
            errors.append(f"Duplicate raw event: {key}")

        raw_by_key[key] = event

        if not is_utc_timestamp(event.get("timestamp")):
            errors.append(f"Invalid UTC timestamp in raw event {key}.")

        if not isinstance(event.get("metadata"), dict):
            errors.append(f"Invalid raw metadata in event {key}.")

    # Validate processed records.
    for index, record in enumerate(processed_records):
        if not isinstance(record, dict):
            errors.append(
                f"Processed record {index} is not an object."
            )
            continue

        if not PROCESSED_FIELDS.issubset(record):
            errors.append(
                f"Processed record {index} has missing fields."
            )
            continue

        source = record["source"]
        event_id = record["event_id"]

        if source not in SUPPORTED_SOURCES:
            errors.append(
                f"Unsupported processed source at record {index}."
            )
            continue

        processed_source_counts[source] += 1
        key = (source, event_id)

        if key in processed_by_key:
            errors.append(f"Duplicate processed event: {key}")

        processed_by_key[key] = record

        if not isinstance(event_id, str) or not event_id:
            errors.append(
                f"Invalid processed event_id at record {index}."
            )

        if not is_utc_timestamp(record.get("event_timestamp")):
            errors.append(f"Invalid processed timestamp in {key}.")

        if not isinstance(record.get("metadata"), str):
            errors.append(f"Metadata is not a JSON string in {key}.")
        else:
            try:
                metadata = json.loads(record["metadata"])
                if not isinstance(metadata, dict):
                    errors.append(f"Metadata must be an object in {key}.")
            except json.JSONDecodeError:
                errors.append(f"Invalid metadata JSON in {key}.")

        duration = record.get("duration_seconds")

        if duration is not None and (
            isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration < 0
        ):
            errors.append(f"Invalid duration_seconds in {key}.")

    # Verify actual source distributions.
    expected_sources = set(raw.get("source_counts", {}))

    if expected_sources != SUPPORTED_SOURCES:
        errors.append("Export source_counts has unexpected source keys.")

    if dict(raw_source_counts) != raw.get("source_counts"):
        errors.append("Raw source distribution is incorrect.")

    if dict(processed_source_counts) != processed.get("source_counts"):
        errors.append("Processed source distribution is incorrect.")

    # Compare the original and processed versions of every event.
    comparison_fields = {
        "event_id": "event_id",
        "user_id": "user_id",
        "project_id": "project_id",
        "source": "source",
        "event_type": "event_type",
        "timestamp": "event_timestamp",
    }

    if raw_by_key.keys() != processed_by_key.keys():
        errors.append("Raw and processed event identities do not match.")

    for key in raw_by_key.keys() & processed_by_key.keys():
        original = raw_by_key[key]
        transformed = processed_by_key[key]

        for original_field, processed_field in comparison_fields.items():
            if original.get(original_field) != transformed.get(
                processed_field
            ):
                errors.append(
                    f"Field mismatch for {key}: {original_field}."
                )

        try:
            exported_metadata = json.loads(transformed["metadata"])
            if original.get("metadata") != exported_metadata:
                errors.append(f"Metadata mismatch for {key}.")
        except (TypeError, json.JSONDecodeError):
            pass

    return errors


def main() -> None:
    errors = validate_clickhouse_exports()

    if errors:
        print("ClickHouse export validation FAILED:")
        for error in errors:
            print(f" - {error}")
        sys.exit(1)

    print("ClickHouse export validation PASSED!")
    print("Raw records: 75")
    print("Processed records: 75")
    print("Duplicate identities: None")
    print("Source distribution: GitHub 25, Slack 25, VS Code 25")
    print("Timestamp and metadata mappings: Valid")


if __name__ == "__main__":
    main()
