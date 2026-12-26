
# CogniStream - ClickHouse Operations for Airflow

## 1. Purpose

This document defines repeatable commands for validating
ClickHouse exports and loading generated event batches.

These commands can be reused by Airflow Python tasks.

## 2. Prerequisites

- ClickHouse server must be running.
- Database: cognistream
- HTTP port: 8123
- Environment variables must be configured in `.env`.
- Python dependencies must be installed in the project virtual environment.

Start the ClickHouse container if it is stopped:

```powershell
docker start cognistream-clickhouse
```

## 3. Validate exported batch files

Run:

```powershell
.\.venv\Scripts\python.exe -m ingestion.validate_clickhouse_exports
```

Expected result:

- Export validation PASSED
- Raw records: 75
- Processed records: 75
- Duplicate identities: None
- Timestamp and metadata mappings: Valid

## 4. Preview ClickHouse batch loading

Run:

```powershell
.\.venv\Scripts\python.exe -m ingestion.insert_clickhouse_batch
```

This performs a dry run.

It checks generated records against existing ClickHouse records
and reports how many records are new.

No database records are inserted in dry-run mode.

## 5. Execute batch loading

Only after reviewing the dry-run output, run:

```powershell
.\.venv\Scripts\python.exe -m ingestion.insert_clickhouse_batch --execute
```

This inserts missing raw and processed records.

Do not run concurrent copies of the same batch loader.

## 6. Post-load verification

Check the raw and processed record counts:

```sql
SELECT count() FROM cognistream.raw_events;

SELECT count() FROM cognistream.processed_events;
```

Check duplicate processed event IDs:

```sql
SELECT count() - uniqExact(event_id)
FROM cognistream.processed_events;
```

Expected duplicate count: 0.

## 7. Airflow task sequence

Recommended task order:

1. Validate exported batch files.
2. Preview the ClickHouse batch load.
3. Execute the approved batch load.
4. Verify database record counts and duplicates.

The execution task should only run after successful validation
and review of the dry-run result.

## 8. Current verification status

- ClickHouse connection: Successful
- ClickHouse version: 25.8.33.6
- Raw records: 79
- Processed records: 79
- Processed duplicate IDs: 0
- Raw records missing event IDs: 0
- Export validation: Passed
- Batch loader dry run: Passed
- New raw records in dry run: 0
- New processed records in dry run: 0

No additional records were inserted during these checks.

## 9. Important note

These commands provide reusable operations for Airflow integration.
They do not create, deploy, or schedule an Airflow DAG.
