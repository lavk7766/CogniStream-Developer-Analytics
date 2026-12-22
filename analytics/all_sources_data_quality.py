
import json
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime

import polars as pl


PROJECT_ROOT = Path(__file__).resolve().parent.parent

FILES = {
    "GitHub": PROJECT_ROOT / "data/generated/github_events.json",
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


def load_events(file_path):
    """Load event records from a JSON list or envelope."""
    with file_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    if isinstance(payload, list):
        return payload

    if isinstance(payload, dict):
        events = payload.get("events", [])
        if isinstance(events, list):
            return events

    raise ValueError(f"Unsupported JSON structure: {file_path}")


def validate_timestamp(value):
    """Check whether a timestamp is valid and timezone-aware."""
    if not isinstance(value, str) or not value.strip():
        return False

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        return parsed.tzinfo is not None
    except ValueError:
        return False


def main():
    all_records = []
    source_counts = {}
    source_issues = defaultdict(Counter)

    print("=" * 65)
    print("COMBINED MULTI-SOURCE DATA QUALITY REPORT")
    print("=" * 65)

    # 1. Load all three datasets
    for source_name, file_path in FILES.items():
        print(f"\nLoading {source_name} data...")

        if not file_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {file_path}"
            )

        records = load_events(file_path)
        source_counts[source_name] = len(records)

        for record in records:
            if not isinstance(record, dict):
                source_issues[source_name]["non_object"] += 1
                continue

            all_records.append({
                "dataset": source_name,
                "record": record
            })

        print(f"Loaded records: {len(records)}")

    print("\n1. SOURCE RECORD SUMMARY")
    print("-" * 35)

    for source_name, count in source_counts.items():
        print(f"{source_name}: {count}")

    print(f"Total loaded records: {sum(source_counts.values())}")
    print(f"Valid object records: {len(all_records)}")

    # 2. Required-field and record validation
    print("\n2. RECORD VALIDATION")
    print("-" * 35)

    for item in all_records:
        source_name = item["dataset"]
        record = item["record"]

        for field in REQUIRED_FIELDS:
            if field not in record or record[field] is None:
                source_issues[source_name]["missing_or_null"] += 1
            elif isinstance(record[field], str) and not record[field].strip():
                source_issues[source_name]["blank_fields"] += 1

        if not validate_timestamp(record.get("timestamp")):
            source_issues[source_name]["invalid_timestamps"] += 1

        if not isinstance(record.get("metadata"), dict):
            source_issues[source_name]["invalid_metadata"] += 1

        expected_source = source_name.lower().replace(" ", "")

        if record.get("source") != expected_source:
            source_issues[source_name]["incorrect_source"] += 1

    # 3. Duplicate checks
    print("\n3. DUPLICATE CHECK")
    print("-" * 35)

    event_id_sources = defaultdict(set)
    source_event_ids = defaultdict(list)
    exact_records = Counter()

    for item in all_records:
        record = item["record"]
        event_id = record.get("event_id")
        source_value = record.get("source")

        if isinstance(event_id, str) and event_id.strip():
            event_id_sources[event_id].add(source_value)
            source_event_ids[(source_value, event_id)].append(
                item["dataset"]
            )

        canonical = json.dumps(
            record,
            sort_keys=True,
            ensure_ascii=False
        )
        exact_records[canonical] += 1

    repeated_source_ids = {
        key: count
        for key, count in Counter(
            (item["record"].get("source"),
             item["record"].get("event_id"))
            for item in all_records
            if item["record"].get("event_id")
        ).items()
        if count > 1
    }

    cross_source_collisions = {
        event_id: sources
        for event_id, sources in event_id_sources.items()
        if len(sources) > 1
    }

    exact_duplicate_groups = sum(
        1 for count in exact_records.values() if count > 1
    )

    print(f"Repeated (source, event_id) pairs: {len(repeated_source_ids)}")
    print(f"Event IDs appearing across different sources: {len(cross_source_collisions)}")
    print(f"Exact duplicate record groups: {exact_duplicate_groups}")

    if cross_source_collisions:
        print("\nCross-source event ID details:")
        for event_id, sources in cross_source_collisions.items():
            print(f"  {event_id}: {sorted(str(s) for s in sources)}")

    # 4. Polars combined DataFrame
    print("\n4. COMBINED POLARS DATAFRAME")
    print("-" * 35)

    rows = []

    for item in all_records:
        record = item["record"]

        rows.append({
            "dataset": item["dataset"],
            "event_id": record.get("event_id"),
            "user_id": record.get("user_id"),
            "source": record.get("source"),
            "event_type": record.get("event_type"),
            "timestamp": record.get("timestamp"),
            "project_id": record.get("project_id"),
        })

    df = pl.DataFrame(rows)

    print(f"Rows: {df.height}")
    print(f"Columns: {df.width}")
    print(f"Column names: {df.columns}")

    print("\nSource distribution:")
    print(
        df.group_by("source")
        .len()
        .sort("source")
    )

    # 5. Final report
    print("\n5. DATA QUALITY SUMMARY")
    print("-" * 35)

    total_issues = sum(
        sum(counts.values())
        for counts in source_issues.values()
    )

    total_issues += len(repeated_source_ids)
    total_issues += len(cross_source_collisions)
    total_issues += exact_duplicate_groups

    for source_name in FILES:
        issues = source_issues[source_name]
        print(f"\n{source_name}:")
        print(f"  Non-object records: {issues['non_object']}")
        print(f"  Missing/null fields: {issues['missing_or_null']}")
        print(f"  Blank fields: {issues['blank_fields']}")
        print(f"  Invalid timestamps: {issues['invalid_timestamps']}")
        print(f"  Invalid metadata: {issues['invalid_metadata']}")
        print(f"  Incorrect source values: {issues['incorrect_source']}")

    print("\n" + "=" * 65)

    if total_issues == 0:
        print("PASS: Combined datasets passed all quality checks.")
    else:
        print(f"REVIEW REQUIRED: {total_issues} issue indicators found.")

    print("=" * 65)


if __name__ == "__main__":
    main()
