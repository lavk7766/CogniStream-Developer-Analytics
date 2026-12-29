# CogniStream Airflow DAG Design

**Owner:** Lav Kumar
**Role:** Pipeline Integration and Airflow
**Design date:** 26 December 2026
**Status:** Initial DAG implementation created — integration, testing and deployment pending

## 1. Purpose

Define the Airflow orchestration structure for the CogniStream developer activity pipeline.

The DAG coordinates ingestion, export, ClickHouse loading, and database validation modules. It defines task dependencies, scheduling, retries, concurrency controls, and failure handling.

An initial DAG implementation has been created. It has passed an initial Python syntax check but has not yet been tested in a working Airflow environment or deployed.

## 2. Existing Components and Interfaces

| Stage | Existing module or function | Responsibility |
|---|---|---|
| Ingestion | `ingestion.runner.run_ingestion()` | Generate, extract, normalize, validate, and save unified events |
| Export | `ingestion.export_clickhouse_batch.main()` | Convert unified events into raw and processed ClickHouse JSON exports |
| Export validation | `ingestion.validate_clickhouse_exports.validate_clickhouse_exports()` | Validate export envelopes, records, IDs, timestamps, and mappings |
| Database readiness | `ingestion.clickhouse_tasks.check_database_readiness(client)` | Check ClickHouse connectivity and required tables |
| Batch loading | `ingestion.insert_clickhouse_batch.load_clickhouse_batch(client, execute=False)` | Preview or insert missing records |
| Database validation | `ingestion.clickhouse_tasks.validate_clickhouse_database(client)` | Validate table counts, duplicate IDs, and raw/processed correspondence |

**Integration note:** These interfaces have been reviewed in the relevant teammate branches. They are not yet available in the current `lav-kumar` branch because the required `ingestion/` directory has not yet been integrated.

## 3. Proposed DAG Structure

The implemented DAG defines the following task sequence:

1. `ingest_activity_events`
2. `export_clickhouse_batch_task`
3. `validate_export_files_task`
4. `check_database_readiness_task`
5. `preview_clickhouse_batch_task`
6. `approve_live_load_task`
7. `execute_clickhouse_batch_task`
8. `validate_database_task`

**Task dependencies:**

```text
ingest_activity_events
        |
        v
export_clickhouse_batch_task
        |
        v
validate_export_files_task
        |
        v
check_database_readiness_task
        |
        v
preview_clickhouse_batch_task
        |
        v
approve_live_load_task
        |
        v
execute_clickhouse_batch_task
        |
        v
validate_database_task
```

The database validation task runs only after successful execution-mode loading.

The preview task uses `execute=False`. The execution task uses `execute=True` and is protected by an explicit approval parameter check.

## 4. Task Responsibilities

### 4.1 Ingest activity events

Call the existing `run_ingestion()` function.

Expected output:

- Unified event file at `data/generated/unified_events.json`.
- Compact execution summary containing status, output path, total count, source counts, and generation timestamp.

The DAG uses mock GitHub ingestion by default. Live GitHub ingestion requires an owner and repository. The GitHub token is read from the environment.

Only the compact summary should be passed through Airflow XCom.

### 4.2 Export ClickHouse batch

Call the existing export logic in `ingestion.export_clickhouse_batch`.

Input:

- `data/generated/unified_events.json`

Expected outputs:

- `data/generated/clickhouse_raw_records.json`
- `data/generated/clickhouse_processed_records.json`

The existing exporter exposes `main()` rather than a dedicated task function returning an export summary.

### 4.3 Validate export files

Call `validate_clickhouse_exports()`.

The function returns a list of validation errors. The Airflow wrapper raises an exception when the list is non-empty. An empty list indicates successful validation.

The implementation calculates SHA-256 checksums for both export files after successful validation.

### 4.4 Check database readiness

Call `check_database_readiness(client)` using a ClickHouse client created from Airflow environment configuration.

Expected checks:

- ClickHouse query succeeds.
- `cognistream.raw_events` exists.
- `cognistream.processed_events` exists.

The client is closed after the task finishes.

### 4.5 Preview batch load

Call `load_clickhouse_batch(client, execute=False)`.

Expected behavior:

- No records are inserted.
- Existing IDs are checked.
- New raw and processed record counts are reported.
- The returned status is `dry_run`.
- The returned execution flag is `False`.

The implementation also attaches the validated export checksums to the preview result.

### 4.6 Approve live load

Require explicit execution parameters before live insertion.

The DAG checks:

- `execute_load` must be `True`.
- `approval_phrase` must exactly match `APPROVE_LIVE_LOAD`.
- A successful dry-run result must be available.

If execution is not enabled, the task returns a preview-mode result and the insertion task skips execution.

**Approval limitation:** This is a trigger-time approval parameter check. It is not an interactive human approval pause after the dry-run result. The dry-run output must be reviewed before a separate execution run is authorized.

### 4.7 Execute batch load

Call `load_clickhouse_batch(client, execute=True)` only after approval.

Expected behavior:

- Insert missing raw records.
- Insert missing processed records.
- Skip existing event IDs.
- Return inserted counts and final table totals.

Before execution, the DAG recalculates both export checksums and compares them with the checksums recorded during validation. If either file has changed, execution is blocked.

The loader must not have concurrent executions for the same batch.

### 4.8 Validate ClickHouse database

Call `validate_clickhouse_database(client)` after successful loading.

Any integrity failure must raise an exception and fail the DAG run.

If no live load was executed, database validation is skipped.

## 5. Scheduling and Concurrency

**Implemented schedule configuration:**

| Setting | Current implementation | Purpose |
|---|---|---|
| Schedule | `@daily` | One scheduled pipeline run per day |
| Start date | 28 December 2026 | Initial configured start date |
| Time zone | `Asia/Kolkata` | India Standard Time |
| Catchup | `False` | Avoid automatically launching historical runs |
| Max active runs | `1` | Prevent overlapping runs of this DAG |

The technical schedule is configured in code. Production scheduling and team approval are still pending.

The export and generated data paths must be accessible to all tasks that use them. If tasks run on different workers or containers, shared storage or an agreed artifact-transfer mechanism is required.

## 6. Retry Policy

**Implemented initial policy:**

- Retries: 2.
- Retry delay: 5 minutes.
- Retry settings are defined in the DAG's default arguments.

The policy is intended to handle transient ingestion, connection, and query failures.

Deterministic validation failures should not be repeatedly retried without correcting the underlying data.

The batch loader skips IDs already present in ClickHouse, supporting safer retries after partial inserts. However, concurrent execution of the same batch must be prevented.

## 7. Failure Handling and Notifications

Any task that raises an exception should be marked failed by Airflow.

Planned failure handling:

1. Stop downstream dependent tasks.
2. Preserve task logs and failure details.
3. Record the DAG run ID and failed task ID.
4. Trigger a configured failure notification callback.
5. Notify the responsible integration or component owner.

**Current status:** Failure notification configuration and callback implementation are pending.

The notification destination and credentials have not yet been specified. Configure them through Airflow connections or secure environment settings. Never commit credentials to source control.

## 8. ClickHouse Connection Management

Existing operational documentation specifies:

- Database: `cognistream`
- HTTP port: `8123`
- Environment-based credentials.

For Airflow:

- Create the ClickHouse client inside the task execution environment.
- Read connection settings from approved secure environment configuration or an Airflow connection.
- Do not hardcode credentials.
- Close the client after each database task.
- Do not assume `localhost` refers to ClickHouse from an Airflow worker.

The current DAG implementation reads:

- `CLICKHOUSE_HOST`
- `CLICKHOUSE_PORT`
- `CLICKHOUSE_USER`
- `CLICKHOUSE_PASSWORD`

The final host and connection configuration must be confirmed for the deployment environment.

## 9. Integration Risks and Open Questions

### 9.1 Source validation mismatch

Earlier integration documentation listed four mock sources:

- GitHub
- Slack
- Jira
- VS Code

Aditya's latest reviewed branch removes Jira from the active ingestion pipeline. The current source set in that branch is:

- GitHub
- Slack
- VS Code

The export validator in that branch defines:

`SUPPORTED_SOURCES = {"github", "slack", "vscode"}`

**Current status:** The source mismatch appears resolved in Aditya's latest branch. These changes still need to be integrated into the `lav-kumar` branch and verified through pipeline testing.

### 9.2 Export and loader file paths

The exporter and loader use:

- `data/generated/unified_events.json`
- `data/generated/clickhouse_raw_records.json`
- `data/generated/clickhouse_processed_records.json`

All tasks must use the same batch artifacts.

Worker-local files must not be assumed to be shared. The deployment must provide shared storage or a suitable artifact-transfer mechanism.

### 9.3 Export callable interface

The exporter currently exposes `main()` rather than a dedicated function returning an export summary.

The DAG calls the existing `main()` function and verifies that the expected export files are created.

A reusable export function may be introduced later if required for better Airflow task communication and testing.

### 9.4 Live-load approval

The loader supports dry-run and execution modes.

Live execution requires:

- A successful dry run.
- `execute_load=True`.
- The exact approval phrase `APPROVE_LIVE_LOAD`.

The current implementation checks these parameters at DAG trigger time. It does not provide a separate interactive approval pause.

The dry-run output must be reviewed before an execution run is authorized.

### 9.5 Deployment configuration

The following remain pending confirmation:

- Airflow installation and deployment environment.
- ClickHouse host accessible from Airflow.
- Shared artifact storage.
- Production schedule approval.
- Retry policy approval.
- Failure notification channel.
- Secure environment and connection configuration.

## 10. Testing Plan

Before deployment, verify:

1. Ingestion task produces a valid unified event file.
2. Export task produces both expected JSON files.
3. Export validation succeeds for the agreed source set.
4. Database readiness detects missing tables and connection failures.
5. Dry-run loading performs no inserts.
6. Execution mode inserts only missing event IDs after approval.
7. Database validation detects duplicate and unmatched event IDs.
8. Failed upstream tasks prevent downstream execution.
9. Retry behavior does not create duplicate records.
10. Failure notifications are delivered through the configured channel.
11. The DAG imports successfully in the target Airflow environment.
12. Shared artifact access works across the configured task execution environment.

## 11. Current Scope and Completion Status

The initial orchestration design and Airflow DAG implementation are available at:

`dags/cognistream_pipeline.py`

The DAG defines an eight-task workflow:

1. Ingest developer activity events.
2. Export raw and processed ClickHouse batches.
3. Validate export files.
4. Check ClickHouse database readiness.
5. Preview the batch using dry-run mode.
6. Check explicit live-load approval parameters.
7. Execute the batch only when approved.
8. Validate the database after execution.

### Implemented in the current branch

- Integrated Aditya's ingestion and export modules.
- Integrated Manash's ClickHouse task and batch-loader modules.
- Implemented the eight-task Airflow DAG and task dependencies.
- Configured a daily schedule with the Asia/Kolkata timezone.
- Configured the start date as 28 December 2026.
- Configured two retries with a five-minute retry delay.
- Limited the DAG to one active run.
- Added dry-run and explicit live-load approval checks.
- Added SHA-256 checksums to detect export changes before execution.
- Added ClickHouse client creation and cleanup inside database tasks.
- Added a task failure callback that logs DAG, task, run and exception details.
- Installed Airflow 3.4.1 in an isolated local `.venv-airflow` environment.
- Initialized the local Airflow metadata database.
- Verified DAG discovery, imports, all eight tasks and their dependencies.

### Testing completed on 28 December 2026

- Mock ingestion completed successfully with 75 events:
  25 GitHub, 25 Slack and 25 VS Code.
- Raw export generated 75 records.
- Processed export generated 75 records.
- Export validation passed.
- Dry-run loader tested separately with a mock ClickHouse client; no inserts were performed.
- Idempotency preview tested separately using existing event IDs; zero new records were reported.
- Airflow mock DAG test completed successfully for ingestion, export and export validation.
- The five database-dependent tasks were marked successful by the DAG test command and were not executed in that test.
- Failure callback attachment was verified on all eight tasks.
- Failure callback logging was tested independently with a simulated exception.
- DAG import check passed after the final code cleanup.

### Pending work and limitations

- Obtain and verify Manash's ClickHouse hosting and connection details.
- Run database readiness, preview and final validation against the actual ClickHouse instance.
- Test approved live insertion against the actual database.
- Verify partial-insert recovery and retry behavior against ClickHouse.
- Configure external email or Slack failure notifications; current callback only logs failures.
- Confirm shared artifact storage for distributed Airflow workers.
- Confirm production schedule and retry policy with the team.
- Configure production secrets and deployment environment.
- Deploy and enable the scheduled DAG.
- Perform a complete end-to-end integration test.

The local mock pipeline and DAG orchestration are verified, but production deployment and live ClickHouse integration remain pending.
