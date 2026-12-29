
"""Reusable ClickHouse task interfaces for Airflow."""

from typing import Any


DATABASE = "cognistream"

REQUIRED_TABLES = (
    "raw_events",
    "processed_events",
)


def _query_value(client: Any, sql: str) -> Any:
    """Execute a query and return its first value."""
    result = client.query(sql)

    if not result.result_rows:
        raise RuntimeError("ClickHouse query returned no results.")

    return result.result_rows[0][0]


def check_database_readiness(client: Any) -> dict[str, Any]:
    """
    Verify ClickHouse connectivity and required table availability.

    Success: returns a structured readiness summary.
    Failure: raises an exception for Airflow to mark the task failed.
    """
    version = _query_value(client, "SELECT version()")

    missing_tables = []

    for table in REQUIRED_TABLES:
        exists = _query_value(
            client,
            f"EXISTS TABLE {DATABASE}.{table}",
        )

        if not exists:
            missing_tables.append(table)

    if missing_tables:
        raise RuntimeError(
            f"Required ClickHouse tables are missing: {missing_tables}"
        )

    return {
        "task_name": "check_database_readiness",
        "status": "success",
        "database": DATABASE,
        "server_version": version,
        "required_tables": list(REQUIRED_TABLES),
    }


def validate_clickhouse_database(
    client: Any,
) -> dict[str, Any]:
    """
    Validate live raw and processed ClickHouse records.

    Checks:
    - Total record counts.
    - Duplicate event IDs in both tables.
    - Raw events missing from processed_events.
    - Processed events missing from raw_events.

    Success: returns validation metrics.
    Failure: raises an exception when integrity checks fail.
    """

    raw_count = _query_value(
        client,
        f"SELECT count() FROM {DATABASE}.raw_events",
    )

    processed_count = _query_value(
        client,
        f"SELECT count() FROM {DATABASE}.processed_events",
    )

    duplicate_raw = _query_value(
        client,
        f"""
        SELECT count()
        FROM (
            SELECT JSONExtractString(raw_payload, 'event_id') AS event_id
            FROM {DATABASE}.raw_events
            WHERE event_id != ''
            GROUP BY event_id
            HAVING count() > 1
        )
        """,
    )

    duplicate_processed = _query_value(
        client,
        f"""
        SELECT count()
        FROM (
            SELECT event_id
            FROM {DATABASE}.processed_events
            GROUP BY event_id
            HAVING count() > 1
        )
        """,
    )

    missing_processed = _query_value(
        client,
        f"""
        SELECT count()
        FROM (
            SELECT DISTINCT
                JSONExtractString(raw_payload, 'event_id') AS event_id
            FROM {DATABASE}.raw_events
            WHERE event_id != ''
        ) AS raw
        WHERE raw.event_id NOT IN (
            SELECT event_id
            FROM {DATABASE}.processed_events
        )
        """,
    )

    missing_raw = _query_value(
        client,
        f"""
        SELECT count()
        FROM (
            SELECT DISTINCT event_id
            FROM {DATABASE}.processed_events
        ) AS processed
        WHERE processed.event_id NOT IN (
            SELECT JSONExtractString(raw_payload, 'event_id')
            FROM {DATABASE}.raw_events
            WHERE JSONExtractString(raw_payload, 'event_id') != ''
        )
        """,
    )

    errors = []

    if duplicate_raw:
        errors.append(f"Duplicate raw event IDs: {duplicate_raw}")

    if duplicate_processed:
        errors.append(
            f"Duplicate processed event IDs: {duplicate_processed}"
        )

    if missing_processed:
        errors.append(
            f"Raw events missing from processed table: {missing_processed}"
        )

    if missing_raw:
        errors.append(
            f"Processed events missing from raw table: {missing_raw}"
        )

    if errors:
        raise RuntimeError(
            "ClickHouse validation failed: " + "; ".join(errors)
        )

    return {
        "task_name": "validate_clickhouse_database",
        "status": "success",
        "raw_count": raw_count,
        "processed_count": processed_count,
        "duplicate_raw_ids": duplicate_raw,
        "duplicate_processed_ids": duplicate_processed,
        "missing_processed_ids": missing_processed,
        "missing_raw_ids": missing_raw,
    }
