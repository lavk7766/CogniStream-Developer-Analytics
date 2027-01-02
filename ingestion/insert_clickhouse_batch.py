
"""Safely insert validated CogniStream events into ClickHouse."""

import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import clickhouse_connect
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_ROOT / "data/generated/clickhouse_raw_records.json"
PROCESSED_FILE = (
    PROJECT_ROOT / "data/generated/clickhouse_processed_records.json"
)


def load_records(file_path, expected_table):
    """Load and validate a generated ClickHouse JSON envelope."""

    with file_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    if not isinstance(payload, dict):
        raise ValueError(f"Invalid JSON envelope in {file_path.name}")

    if payload.get("table") != expected_table:
        raise ValueError(f"Unexpected table in {file_path.name}")

    records = payload.get("records")

    if not isinstance(records, list):
        raise ValueError(f"Invalid records list in {file_path.name}")

    if payload.get("total_count") != len(records):
        raise ValueError(f"Record count mismatch in {file_path.name}")

    return records


def get_existing_ids(client):
    """Retrieve existing event IDs from both ClickHouse tables."""

    processed_result = client.query(
        "SELECT event_id FROM cognistream.processed_events"
    )

    raw_result = client.query(
        """
        SELECT JSONExtractString(raw_payload, 'event_id')
        FROM cognistream.raw_events
        WHERE JSONExtractString(raw_payload, 'event_id') != ''
        """
    )

    processed_ids = {row[0] for row in processed_result.result_rows}
    raw_ids = {row[0] for row in raw_result.result_rows}

    return raw_ids, processed_ids


def parse_timestamp(value):
    """Convert ISO timestamp strings into timezone-aware datetimes."""

    timestamp = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if timestamp.tzinfo is None:
        raise ValueError("Event timestamp must include a timezone.")

    return timestamp


def load_clickhouse_batch(
    client: Any,
    execute: bool = False,
    raw_file: Path = RAW_FILE,
    processed_file: Path = PROCESSED_FILE,
) -> dict[str, Any]:
    """
    Load generated raw and processed records into ClickHouse.

    execute=False previews the operation without inserting records.
    execute=True inserts only records whose event IDs are missing.

    Returns a structured summary. Raises exceptions on failure.
    """

    raw_records = load_records(
        raw_file,
        "cognistream.raw_events",
    )

    processed_records = load_records(
        processed_file,
        "cognistream.processed_events",
    )

    raw_by_id = {
        json.loads(record["raw_payload"])["event_id"]: record
        for record in raw_records
    }

    processed_by_id = {
        record["event_id"]: record
        for record in processed_records
    }

    if len(raw_by_id) != len(raw_records):
        raise ValueError("Duplicate event IDs found in raw records.")

    if len(processed_by_id) != len(processed_records):
        raise ValueError("Duplicate event IDs found in processed records.")

    if set(raw_by_id) != set(processed_by_id):
        raise ValueError("Raw and processed event IDs do not match.")

    raw_ids, processed_ids = get_existing_ids(client)

    missing_raw = [
        raw_by_id[event_id]
        for event_id in raw_by_id
        if event_id not in raw_ids
    ]

    missing_processed = [
        processed_by_id[event_id]
        for event_id in processed_by_id
        if event_id not in processed_ids
    ]

    summary = {
        "task_name": "load_clickhouse_batch",
        "status": "dry_run" if not execute else "success",
        "executed": execute,
        "generated_raw_records": len(raw_records),
        "generated_processed_records": len(processed_records),
        "new_raw_records": len(missing_raw),
        "new_processed_records": len(missing_processed),
        "inserted_raw_records": 0,
        "inserted_processed_records": 0,
        "raw_table_total": None,
        "processed_table_total": None,
    }

    if not execute:
        return summary

    if missing_raw:
        raw_rows = [
            [record["source"], record["raw_payload"]]
            for record in missing_raw
        ]

        client.insert(
            "cognistream.raw_events",
            raw_rows,
            column_names=["source", "raw_payload"],
        )

        summary["inserted_raw_records"] = len(raw_rows)

    if missing_processed:
        processed_rows = [
            [
                record["event_id"],
                record["user_id"],
                record["project_id"],
                record["source"],
                record["event_type"],
                parse_timestamp(record["event_timestamp"]),
                record["duration_seconds"],
                record["metadata"],
            ]
            for record in missing_processed
        ]

        client.insert(
            "cognistream.processed_events",
            processed_rows,
            column_names=[
                "event_id",
                "user_id",
                "project_id",
                "source",
                "event_type",
                "event_timestamp",
                "duration_seconds",
                "metadata",
            ],
        )

        summary["inserted_processed_records"] = len(processed_rows)

    summary["raw_table_total"] = client.query(
        "SELECT count() FROM cognistream.raw_events"
    ).result_rows[0][0]

    summary["processed_table_total"] = client.query(
        "SELECT count() FROM cognistream.processed_events"
    ).result_rows[0][0]

    return summary


def main(
    execute=False,
    raw_file=RAW_FILE,
    processed_file=PROCESSED_FILE,
):
    """Command-line entry point."""

    load_dotenv(PROJECT_ROOT / ".env")

    username = os.getenv("CLICKHOUSE_USER")
    password = os.getenv("CLICKHOUSE_PASSWORD")

    if not username or not password:
        raise RuntimeError("ClickHouse credentials are missing from .env")

    client = clickhouse_connect.get_client(
        host="localhost",
        port=8123,
        username=username,
        password=password,
        database="cognistream",
    )

    try:
        summary = load_clickhouse_batch(
            client,
            execute=execute,
            raw_file=raw_file,
            processed_file=processed_file,
        )

        print("\nClickHouse insertion summary")
        print("----------------------------")

        for key, value in summary.items():
            print(f"{key}: {value}")

        if not execute:
            print("\nDRY RUN: No database records were inserted.")

    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Safely insert CogniStream events into ClickHouse."
    )

    parser.add_argument(
        "--raw-file",
        type=Path,
        default=RAW_FILE,
        help="Path to the raw events JSON file.",
    )

    parser.add_argument(
        "--processed-file",
        type=Path,
        default=PROCESSED_FILE,
        help="Path to the processed events JSON file.",
    )

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually insert missing records. Without this flag, only preview.",
    )

    args = parser.parse_args()

    main(
        execute=args.execute,
        raw_file=args.raw_file,
        processed_file=args.processed_file,
    )