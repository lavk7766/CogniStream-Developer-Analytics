
"""Transform CogniStream events into ClickHouse-compatible records."""

import json
from collections.abc import Iterable, Mapping
from typing import Any

from ingestion.common.schema import ActivityEvent


def _coerce_event(event: ActivityEvent | Mapping[str, Any]) -> ActivityEvent:
    """Accept either an ActivityEvent or a serialized event dictionary."""
    if isinstance(event, ActivityEvent):
        return event

    if isinstance(event, Mapping):
        return ActivityEvent.from_dict(dict(event))

    raise TypeError(
        "Expected ActivityEvent or a serialized event dictionary."
    )


def _serialize_json(value: Any, field_name: str) -> str:
    """Serialize a value into a valid, compact JSON string."""
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{field_name} must contain JSON-serializable values."
        ) from exc


def to_clickhouse_raw_record(
    event: ActivityEvent | Mapping[str, Any],
) -> dict[str, str]:
    """
    Create a record for cognistream.raw_events.

    raw_record_id and ingested_at are omitted because the database
    is responsible for generating them.
    """
    normalized_event = _coerce_event(event)
    payload = normalized_event.to_dict()

    return {
        "source": payload["source"],
        "raw_payload": _serialize_json(payload, "Event payload"),
    }


def to_clickhouse_processed_record(
    event: ActivityEvent | Mapping[str, Any],
) -> dict[str, Any]:
    """
    Create a record for cognistream.processed_events.

    Maps timestamp to event_timestamp and serializes metadata.
    duration_seconds remains None because the current common
    event schema does not provide event-duration measurements.
    """
    normalized_event = _coerce_event(event)
    payload = normalized_event.to_dict()

    return {
        "event_id": payload["event_id"],
        "user_id": payload["user_id"],
        "project_id": payload["project_id"],
        "source": payload["source"],
        "event_type": payload["event_type"],
        "event_timestamp": payload["timestamp"],
        "duration_seconds": None,
        "metadata": _serialize_json(
            payload["metadata"],
            "Event metadata",
        ),
    }


def serialize_clickhouse_batch(
    events: Iterable[ActivityEvent | Mapping[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """
    Convert an event collection into raw and processed records.

    Duplicate detection and database insertion are deliberately
    left to the downstream processing/database layer.
    """
    normalized_events = [_coerce_event(event) for event in events]

    return {
        "raw_events": [
            to_clickhouse_raw_record(event)
            for event in normalized_events
        ],
        "processed_events": [
            to_clickhouse_processed_record(event)
            for event in normalized_events
        ],
    }
