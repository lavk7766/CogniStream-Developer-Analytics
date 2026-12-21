
"""Validated batch insertion into CogniStream ClickHouse tables."""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Sequence

from ingestion.common.schema import ActivityEvent, Source


logger = logging.getLogger("cognistream.clickhouse_writer")

RAW_COLUMNS = ("source", "raw_payload")

PROCESSED_COLUMNS = (
    "event_id",
    "user_id",
    "project_id",
    "source",
    "event_type",
    "event_timestamp",
    "duration_seconds",
    "metadata",
)

IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _validate_identifier(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER_PATTERN.fullmatch(value):
        raise ValueError(f"Invalid ClickHouse {field_name}: {value!r}")
    return value


def _parse_utc_timestamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise ValueError("event_timestamp must be an ISO 8601 string.")

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Invalid event_timestamp.") from exc

    if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
        raise ValueError("event_timestamp must be timezone-aware UTC.")

    return parsed.astimezone(timezone.utc)


class ClickHouseWriter:
    """
    Insert validated CogniStream records into ClickHouse.

    The client is injected so the writer can be tested without
    requiring a live ClickHouse connection.
    """

    def __init__(
        self,
        client: Any,
        database: str = "cognistream",
        raw_table: str = "raw_events",
        processed_table: str = "processed_events",
    ) -> None:
        self.client = client
        self.database = _validate_identifier(database, "database")
        self.raw_table = _validate_identifier(raw_table, "raw table")
        self.processed_table = _validate_identifier(
            processed_table, "processed table"
        )

    @staticmethod
    def _prepare_raw_records(
        records: Sequence[dict[str, Any]],
    ) -> tuple[list[list[Any]], set[tuple[str, str]]]:
        rows = []
        identities = set()

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise ValueError(f"Raw record {index} must be an object.")

            source = record.get("source")
            raw_payload = record.get("raw_payload")

            if not isinstance(raw_payload, str):
                raise ValueError(f"Raw payload {index} must be a string.")

            try:
                payload = json.loads(raw_payload)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Raw payload {index} contains invalid JSON."
                ) from exc

            if not isinstance(payload, dict):
                raise ValueError(f"Raw payload {index} must be an object.")

            try:
                event = ActivityEvent.from_dict(payload)
            except (TypeError, ValueError, KeyError) as exc:
                raise ValueError(
                    f"Raw payload {index} failed event validation: {exc}"
                ) from exc

            normalized_source = (
                event.source.value
                if isinstance(event.source, Source)
                else str(event.source)
            )

            if source != normalized_source:
                raise ValueError(f"Raw source mismatch at record {index}.")

            identity = (normalized_source, event.event_id)

            if identity in identities:
                raise ValueError(f"Duplicate raw event: {identity}")

            identities.add(identity)
            rows.append([normalized_source, raw_payload])

        return rows, identities

    @staticmethod

    @staticmethod
    def _prepare_processed_records(
        records: Sequence[dict[str, Any]],
    ) -> tuple[list[list[Any]], set[tuple[str, str]]]:
        rows = []
        identities = set()

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise ValueError(
                    f"Processed record {index} must be an object."
                )

            missing = set(PROCESSED_COLUMNS) - set(record)

            if missing:
                raise ValueError(
                    f"Processed record {index} is missing: {sorted(missing)}"
                )

            event_id = record["event_id"]
            user_id = record["user_id"]
            project_id = record["project_id"]
            source = record["source"]
            event_type = record["event_type"]

            # Validate required string fields.
            for field_name, value in (
                ("event_id", event_id),
                ("user_id", user_id),
                ("event_type", event_type),
            ):
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Processed record {index}: "
                        f"{field_name} is required."
                    )

            # project_id accepts None or a non-empty string.
            if project_id is not None:
                if (
                    not isinstance(project_id, str)
                    or not project_id.strip()
                ):
                    raise ValueError(
                        f"Processed record {index}: "
                        "project_id must be a non-empty string or null."
                    )

            # Validate source.
            try:
                source = Source(source).value
            except (ValueError, TypeError) as exc:
                raise ValueError(
                    f"Unsupported processed source at record {index}."
                ) from exc

            # Validate duration.
            duration = record["duration_seconds"]

            if duration is not None and (
                isinstance(duration, bool)
                or not isinstance(duration, int)
                or duration < 0
            ):
                raise ValueError(
                    f"Invalid duration_seconds at record {index}."
                )

            # Validate metadata JSON.
            metadata_json = record["metadata"]

            if not isinstance(metadata_json, str):
                raise ValueError(
                    f"Metadata at record {index} must be a JSON string."
                )

            try:
                metadata = json.loads(metadata_json)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid metadata JSON at record {index}."
                ) from exc

            if not isinstance(metadata, dict):
                raise ValueError(
                    f"Metadata at record {index} "
                    "must contain a JSON object."
                )

            # Validate timestamp.
            timestamp = _parse_utc_timestamp(
                record["event_timestamp"]
            )

            # Check duplicate event identities.
            identity = (source, event_id)

            if identity in identities:
                raise ValueError(
                    f"Duplicate processed event: {identity}"
                )

            identities.add(identity)

            # Append every valid row, including rows with project_id=None.
            rows.append([
                event_id,
                user_id,
                project_id,
                source,
                event_type,
                timestamp,
                duration,
                metadata_json,
            ])

        return rows, identities

    def insert_raw_records(
        self, records: Sequence[dict[str, Any]]
    ) -> int:
        rows, _ = self._prepare_raw_records(records)

        if not rows:
            logger.info("No raw records to insert.")
            return 0

        self.client.insert(
            table=self.raw_table,
            data=rows,
            column_names=list(RAW_COLUMNS),
            database=self.database,
        )

        logger.info("Inserted %s raw records.", len(rows))
        return len(rows)

    def insert_processed_records(
        self, records: Sequence[dict[str, Any]]
    ) -> int:
        rows, _ = self._prepare_processed_records(records)

        if not rows:
            logger.info("No processed records to insert.")
            return 0

        self.client.insert(
            table=self.processed_table,
            data=rows,
            column_names=list(PROCESSED_COLUMNS),
            database=self.database,
        )

        logger.info("Inserted %s processed records.", len(rows))
        return len(rows)

    def insert_exports(
        self,
        raw_records: Sequence[dict[str, Any]],
        processed_records: Sequence[dict[str, Any]],
    ) -> dict[str, int]:
        """
        Validate both batches before inserting either one.

        Note: ClickHouse inserts into two separate tables are not
        an atomic transaction. A failure during the second insert
        may leave the raw insert committed.
        """
        raw_rows, raw_ids = self._prepare_raw_records(raw_records)
        processed_rows, processed_ids = self._prepare_processed_records(
            processed_records
        )

        if raw_ids != processed_ids:
            raise ValueError(
                "Raw and processed exports contain different event identities."
            )

        if not raw_rows:
            logger.info("Both ClickHouse export batches are empty.")
            return {"raw_inserted": 0, "processed_inserted": 0}

        self.client.insert(
            table=self.raw_table,
            data=raw_rows,
            column_names=list(RAW_COLUMNS),
            database=self.database,
        )
        logger.info("Inserted %s raw records.", len(raw_rows))

        try:
            if processed_rows:
                self.client.insert(
                    table=self.processed_table,
                    data=processed_rows,
                    column_names=list(PROCESSED_COLUMNS),
                    database=self.database,
                )
                logger.info(
                    "Inserted %s processed records.", len(processed_rows)
                )
        except Exception:
            logger.exception(
                "Processed insert failed after raw insert succeeded. "
                "Raw records may already be committed; check the database "
                "before retrying."
            )
            raise

        return {
            "raw_inserted": len(raw_rows),
            "processed_inserted": len(processed_rows),
        }
