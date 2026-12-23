
# CogniStream ClickHouse Data Handoff

## 1. Purpose

This document describes the handoff between Python ingestion and the ClickHouse data-processing layer.

The ingestion module generates normalized developer activity events and converts them into records compatible with the proposed ClickHouse raw_events and processed_events tables.

## 2. Current Source Coverage

The active mock ingestion pipeline supports:

- GitHub
- Slack
- VS Code

Jira is excluded from the active pipeline pending team scope agreement.

## 3. Generated Dataset

The unified dataset contains 75 events:

| Source | Events |
|---|---:|
| GitHub | 25 |
| Slack | 25 |
| VS Code | 25 |
| Total | 75 |

## 4. ClickHouse Export Files

Generated files are stored in data/generated/.

| File | Description | Records |
|---|---|---:|
| clickhouse_raw_records.json | Raw-stage event records | 75 |
| clickhouse_processed_records.json | Database-mapped event records | 75 |

## 5. Field Mapping

| Ingestion field | ClickHouse field |
|---|---|
| event_id | event_id |
| user_id | user_id |
| project_id | project_id |
| source | source |
| event_type | event_type |
| timestamp | event_timestamp |
| duration_seconds | null |
| metadata | JSON-serialized metadata |

The database is expected to generate raw_record_id and ingested_at.

## 6. Export Commands

Generate ClickHouse-compatible exports:

    python -m ingestion.export_clickhouse_batch

Validate the exported files:

    python -m ingestion.validate_clickhouse_exports

Run the complete automated test suite:

    python -m unittest discover -s tests -v

## 7. Validation Results

Latest verification:

- 75 raw records generated.
- 75 processed records generated.
- No duplicate (source, event_id) combinations detected.
- Source distributions match.
- UTC timestamps validated.
- Metadata JSON validated.
- Raw and processed event mappings compared successfully.
- 100 automated tests passed.

## 8. Important Implementation Notes

- duration_seconds is currently null because the common event schema does not capture event durations.
- project_id is currently required by the Python schema.
- Metadata is serialized into a JSON string for ClickHouse compatibility.
- Duplicate detection is validated in the export layer, but database-level duplicate handling remains pending.
- The raw_payload currently contains the serialized normalized ActivityEvent, not the untouched upstream API response envelope.
- Actual ClickHouse insertion has not yet been implemented or tested.

## 9. Pending Integration Work

1. Obtain the actual ClickHouse CREATE TABLE definitions.
2. Confirm column types, defaults and nullability.
3. Confirm duplicate-handling strategy.
4. Implement the ClickHouse database writer.
5. Insert and verify raw records.
6. Validate and insert processed records.
7. Perform end-to-end ingestion testing with the Airflow pipeline.

## Insert Failure Handling and Retry Safety

### Current insertion sequence

The ClickHouse writer performs the following operations:

1. Validates raw and processed export batches.
2. Verifies that both batches contain matching event identities.
3. Inserts records into `raw_events`.
4. Inserts records into `processed_events`.

The two table insertions are separate operations and do not form an atomic transaction.

### Tested failure scenarios

**Scenario 1: Raw insert failure**

- The raw insertion raises an exception.
- The exception propagates to the caller.
- Processed insertion is not attempted.

**Scenario 2: Processed insert failure**

- Raw insertion succeeds.
- Processed insertion raises an exception.
- The failure is logged and propagated.
- Raw records may already be committed.

Both scenarios are covered by automated writer tests using a mocked ClickHouse client.

### Current limitations

- Automatic database retries are not implemented.
- Cross-table atomicity is not guaranteed.
- Database-level duplicate detection has not been verified.
- Repeating a batch after a partial failure may create duplicate records.
- Current unit tests do not establish live database insertion behaviour.

### Retry and recovery strategy

Before enabling automatic retries, coordinate with the ClickHouse database owner to confirm:

- Table engine and deduplication configuration.
- Insert deduplication settings.
- Support for stable `insert_deduplication_token` values.
- Appropriate batch identity and retry behaviour.

Until this configuration is confirmed, do not blindly retry an entire batch after a partial insertion failure. Verify the affected records in both tables before retrying.

### Integration status

The writer, validation, connection factory and health-check implementations are locally tested.

Live ClickHouse insertion and database-level retry safety remain pending successful Tailscale connectivity and database configuration verification.
## Application-Level Idempotency

The ClickHouse writer implements application-level idempotency using
(source, event_id) as the logical event identity.

Before insertion, it checks existing records independently in
raw_events and processed_events.

The writer:
- Skips existing records when their contents match.
- Inserts only missing records.
- Rejects conflicting records with the same identity.
- Supports recovery when one table contains an event and the other does not.
- Rechecks database state when a previously failed batch is submitted again.

### Limitations

- Designed initially for a single active writer.
- Concurrent check-and-insert operations are not protected against races.
- Native non-replicated MergeTree deduplication is unavailable with the
  currently configured deduplication window of zero.
- Automatic retry scheduling is not implemented.
- Live database behaviour has not yet been verified.

Multiple concurrent writers will require additional coordination,
such as a durable idempotency ledger or an external locking mechanism.