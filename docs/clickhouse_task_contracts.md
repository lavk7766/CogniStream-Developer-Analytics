
# ClickHouse Task Contracts for Airflow

## 1. Purpose

This document defines the reusable ClickHouse task interfaces, expected success signals, and failure conditions for future Airflow orchestration.

The tasks are designed to support database readiness checks, batch loading, and post-load validation.

These interfaces do not deploy or schedule an Airflow DAG.

## 2. Task 1: Database Readiness

**Function:** `check_database_readiness(client)`

**Module:** `ingestion/clickhouse_tasks.py`

### Responsibilities

- Connect to ClickHouse using the supplied client.
- Retrieve the ClickHouse server version.
- Verify that the `cognistream` database contains:
  - `raw_events`
  - `processed_events`

### Success signal

Returns a dictionary containing:

- `task_name`: `check_database_readiness`
- `status`: `success`
- `database`: `cognistream`
- `server_version`: detected ClickHouse version
- `required_tables`: required table names

### Failure signal

Raises `RuntimeError` when:

- A required table is missing.
- A query returns no results.

A connection or query exception also causes the task to fail.

## 3. Task 2: Batch Loading

**Function:** `load_clickhouse_batch(client, execute=False)`

**Module:** `ingestion/insert_clickhouse_batch.py`

### Responsibilities

- Read generated raw and processed JSON export files.
- Validate table names and record counts.
- Check duplicate event IDs.
- Verify that raw and processed exports contain matching event IDs.
- Identify records that are not already present in ClickHouse.
- Support safe retries by skipping existing event IDs.

### Dry-run success signal

With `execute=False`, the function:

- Does not insert records.
- Reports the number of new raw records.
- Reports the number of new processed records.
- Returns `status: dry_run`.
- Returns `executed: false`.

### Execution success signal

With `execute=True`, the function:

- Inserts missing raw records.
- Inserts missing processed records.
- Retrieves final table totals.
- Returns `status: success`.
- Reports inserted record counts.

### Failure signal

The task fails if:

- Export files are missing or invalid.
- Table names or record counts are incorrect.
- Duplicate or mismatched event IDs are detected.
- ClickHouse queries or inserts fail.

If one table insert succeeds and the other fails, a retry checks existing IDs and skips records already inserted.

**Safety:** Live execution must only be enabled after the database load is explicitly approved.

## 4. Task 3: Database Validation

**Function:** `validate_clickhouse_database(client)`

**Module:** `ingestion/clickhouse_tasks.py`

### Responsibilities

- Retrieve raw and processed table counts.
- Check for duplicate event IDs.
- Check for raw events without processed counterparts.
- Check for processed events without raw counterparts.

### Success signal

Returns a dictionary containing:

- `task_name`: `validate_clickhouse_database`
- `status`: `success`
- `raw_count`: raw table record count
- `processed_count`: processed table record count
- Duplicate and missing-record validation counts.

### Failure signal

Raises `RuntimeError` when:

- Duplicate event IDs are found.
- Raw events are missing processed counterparts.
- Processed events are missing raw counterparts.
- Database validation queries fail.

## 5. Recommended Airflow Task Sequence

The intended orchestration order is:

1. Database readiness check.
2. Batch loading.
3. Database validation.

The validation task should run only after the loading task succeeds.

The batch loader should use dry-run mode during initial verification. Live execution requires explicit approval.

## 6. Expected Operational Signals

| Task | Expected success | Failure condition |
|---|---|---|
| Readiness | Required tables exist | Missing table or query failure |
| Batch loading | Dry-run or successful insert | Invalid export or insert failure |
| Validation | No duplicate or missing IDs | Duplicate or unmatched IDs |

## 7. Testing and Scope

The following automated tests were executed:

- `tests/test_clickhouse_tasks.py`
- `tests/test_clickhouse_adapter.py`
- `tests/test_clickhouse_export_validation.py`
- `tests/test_airflow_runner.py`

**Latest combined result:** 27 tests passed.

The batch loader's execute-mode behavior was tested with a mocked ClickHouse client. No live database insert was performed during these tests.

This document defines task interfaces and expected behavior. Airflow DAG implementation, deployment, and scheduling are separate future steps.
