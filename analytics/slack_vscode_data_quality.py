
"""Data quality checks for Slack and VS Code sample events."""

import json
from pathlib import Path
from datetime import datetime
from collections import Counter

import polars as pl


PROJECT_ROOT = Path(__file__).resolve().parent.parent

FILES = {
    "Slack": PROJECT_ROOT / "data/generated/slack_events.json",
    "VS Code": PROJECT_ROOT / "data/generated/vscode_events.json",
}

REQUIRED_FIELDS = [
    "event_id",
    "user_id",
    "source",
    "event_type",
    "timestamp",
    "metadata",
]


def check_dataset(name, file_path):

    print("\n" + "=" * 65)
    print(f"DATA QUALITY REPORT: {name}")
    print("=" * 65)

    with file_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    events = payload.get("events", [])

    print(f"Total records: {len(events)}")

    # Separate dictionary records from malformed entries.
    valid_objects = [event for event in events if isinstance(event, dict)]
    non_object_records = len(events) - len(valid_objects)

    # Check missing and null required fields.
    missing_fields = Counter()
    blank_fields = Counter()

    for event in valid_objects:
        for field in REQUIRED_FIELDS:
            value = event.get(field)

            if field not in event or value is None:
                missing_fields[field] += 1
            elif isinstance(value, str) and not value.strip():
                blank_fields[field] += 1

    # Create a Polars DataFrame for core fields.
    columns = [
        "event_id",
        "user_id",
        "source",
        "event_type",
        "timestamp",
        "project_id",
    ]

    rows = [
        {column: event.get(column) for column in columns}
        for event in valid_objects
    ]

    df = pl.DataFrame(rows, infer_schema_length=None, strict=False)

    print("\n1. NULL VALUE CHECK")
    print("-------------------")

    null_counts = df.null_count().to_dicts()[0]

    for column, count in null_counts.items():
        print(f"{column}: {count} null values")

    # Check duplicate event IDs.
    print("\n2. DUPLICATE CHECK")
    print("------------------")

    event_ids = [
        event.get("event_id")
        for event in valid_objects
        if isinstance(event.get("event_id"), str)
        and event.get("event_id").strip()
    ]

    id_counts = Counter(event_ids)

    duplicate_ids = {
        event_id: count
        for event_id, count in id_counts.items()
        if count > 1
    }

    canonical_records = [
        json.dumps(event, sort_keys=True, ensure_ascii=False)
        for event in valid_objects
    ]

    full_duplicate_count = (
        len(canonical_records) - len(set(canonical_records))
    )

    print(f"Duplicate event IDs: {len(duplicate_ids)}")
    print(f"Extra repeated event ID records: "
          f"{sum(count - 1 for count in duplicate_ids.values())}")
    print(f"Exact duplicate records: {full_duplicate_count}")

    # Check malformed timestamps and record structure.
    print("\n3. MALFORMED RECORD CHECK")
    print("-------------------------")

    invalid_timestamps = []
    invalid_metadata = []
    invalid_sources = []
    missing_required_records = []

    expected_source = name.lower().replace(" ", "")

    for index, event in enumerate(valid_objects):

        # Required field validation.
        if any(
            event.get(field) is None
            or (
                isinstance(event.get(field), str)
                and not event.get(field).strip()
            )
            for field in REQUIRED_FIELDS
        ):
            missing_required_records.append(index)

        # Timestamp validation.
        timestamp = event.get("timestamp")

        if isinstance(timestamp, str) and timestamp.strip():
            try:
                parsed = datetime.fromisoformat(
                    timestamp.replace("Z", "+00:00")
                )

                if parsed.tzinfo is None:
                    raise ValueError("Timezone missing")

            except ValueError:
                invalid_timestamps.append(index)
        else:
            invalid_timestamps.append(index)

        # Metadata must be a JSON object.
        if not isinstance(event.get("metadata"), dict):
            invalid_metadata.append(index)

        # Source must match the file.
        if event.get("source") != expected_source:
            invalid_sources.append(index)

    print(f"Non-object records: {non_object_records}")
    print(f"Records with missing required fields: "
          f"{len(missing_required_records)}")
    print(f"Blank required field occurrences: "
          f"{sum(blank_fields.values())}")
    print(f"Invalid timestamps: {len(invalid_timestamps)}")
    print(f"Invalid metadata objects: {len(invalid_metadata)}")
    print(f"Incorrect source values: {len(invalid_sources)}")

    print("\n4. POLARS DATAFRAME SUMMARY")
    print("---------------------------")
    print(f"Rows: {df.height}")
    print(f"Columns: {df.width}")
    print(f"Column names: {df.columns}")

    print("\n5. QUALITY RESULT")
    print("-----------------")

    issue_count = (
        non_object_records
        + len(duplicate_ids)
        + full_duplicate_count
        + len(missing_required_records)
        + len(invalid_timestamps)
        + len(invalid_metadata)
        + len(invalid_sources)
    )

    if issue_count == 0:
        print("PASS: No data quality issues detected.")
    else:
        print(f"REVIEW REQUIRED: {issue_count} issue indicators found.")

    return df


def main():

    for name, file_path in FILES.items():

        if not file_path.exists():
            print(f"File not found: {file_path}")
            continue

        check_dataset(name, file_path)


if __name__ == "__main__":
    main()
