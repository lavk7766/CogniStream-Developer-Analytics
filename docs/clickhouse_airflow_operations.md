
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

## 10. Fresh Synthetic Batch Generation

Generate a separate synthetic dataset using a new seed:

```powershell
python -m ingestion.runner --count-per-source 25 --seed 43 --output data/generated/unified_events_fresh.json
```

The ingestion runner currently uses mock GitHub, Slack, and VS Code event generators.

Using a different seed generates different deterministic event identities.

This operation does not insert records into ClickHouse.

## 11. Configurable ClickHouse Export

Export the fresh dataset into a separate directory:

```powershell
python -m ingestion.export_clickhouse_batch --input data/generated/unified_events_fresh.json --output-dir data/generated/fresh_batch
```

The exporter supports custom input files and output directories without overwriting the default batch when a separate output directory is selected.

## 12. Configurable Batch Loading

Preview the fresh batch:

```powershell
python -m ingestion.insert_clickhouse_batch --raw-file data/generated/fresh_batch/clickhouse_raw_records.json --processed-file data/generated/fresh_batch/clickhouse_processed_records.json
```

Dry-run mode remains enabled by default.

Actual insertion requires the explicit `--execute` flag and approval before loading synthetic records into a shared database.

## 13. Verification Results — January 2, 2027

| Verification | Result |
|---|---|
| ClickHouse connectivity | Passed |
| Fresh synthetic events generated | 75 |
| Raw records exported | 75 |
| Processed records exported | 75 |
| New raw records identified | 75 |
| New processed records identified | 75 |
| Records inserted | 0 |
| Existing database raw records | 79 |
| Existing database processed records | 79 |
| Complete automated test suite | 143 passed |

## 14. ClickHouse Memory Monitoring

Monitor container memory utilization:

```powershell
docker stats cognistream-clickhouse --no-stream
```

Inspect recent memory-limit errors:

```powershell
docker exec cognistream-clickhouse bash -c "grep -a 'MEMORY_LIMIT_EXCEEDED' /var/log/clickhouse-server/clickhouse-server.err.log | tail -n 5"
```

The latest inspected memory-limit error was recorded on December 31, 2026.

On January 2, 2027, sampled container memory utilization was 14.51%.

Persistent memory configuration and long-term stability remain under investigation.

## 15. Current Limitations

- Generated events are synthetic, not live developer activity.
- Automated Airflow scheduling has not been verified.
- Live source ingestion has not been verified.
- Fresh batch insertion requires approval.
- Permanent resolution of background merge memory warnings has not been verified.

## 16. Fresh Batch Loading Results — January 2, 2027

- Fresh synthetic raw records inserted: 75
- Fresh synthetic processed records inserted: 75
- Total raw records: 154
- Total processed records: 154
- Raw duplicate IDs: 0
- Processed duplicate IDs: 0
- Latest event timestamp (UTC): 2026-12-31 11:59:14.527
- Latest ingestion timestamp (UTC): 2027-01-02 07:52:57.616
- Repeat dry-run: Passed
- New records identified on repeat dry-run: 0

Manual synthetic batch ingestion and duplicate prevention were successfully verified.

Live-source ingestion and automated Airflow scheduling remain unverified.

## 17. Post-Insertion Memory Verification

- Container memory usage: 729.3 MiB
- Memory utilization: 18.90%
- CPU utilization: 15.69%
- Active background merges: None
- Latest recorded memory error: December 31, 2026
- No newer memory-limit errors observed in the inspected log.

Persistent memory configuration remains pending.
Continued monitoring is recommended.