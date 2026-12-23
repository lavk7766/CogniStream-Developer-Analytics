# CogniStream API Integration Contract

**Project:** CogniStream Developer Analytics
**Prepared by:** Lav Kumar
**Date:** 20 December 2026
**Status:** Draft — Pending Team Approval

## 1. Purpose

This document defines the integration contract between Python ingestion, Apache Airflow, ClickHouse, FastAPI and the React dashboard.

The contract reflects the currently available implementation and team updates. Unconfirmed decisions remain explicitly marked as pending.

## 2. Component Responsibilities

| Component | Responsible Member | Responsibility |
|---|---|---|
| Python ingestion | Aditya Singh Bisht | Generate and normalize activity events from supported mock sources. |
| ClickHouse and Polars | Manash Mandal | Store, validate, transform and prepare activity data for analytics. |
| Airflow and FastAPI | Lav Kumar | Orchestrate pipeline execution and expose analytics through API endpoints. |
| React and Tremor dashboard | Ankush Pal | Display analytics using KPI cards, charts and activity visualizations. |

## 3. Active Ingestion Sources

Based on Aditya's latest ClickHouse handoff (`0b86a1a`, 20 December 2026), the active mock ingestion pipeline supports three sources:

- `github`
- `slack`
- `vscode`

Jira is excluded from the active pipeline pending team scope agreement. Earlier ingestion commits supported four mock sources, including Jira, but the latest handoff defines the current three-source export scope.

These are mock ingestion sources. This does not establish live ingestion from the external GitHub, Slack or other service APIs.

The team must still explicitly confirm which of the three active sources will be integrated first.

## 4. Common Ingestion Event Schema

The current ActivityEvent model uses the following structure:

```json
{
  "event_id": "EVT001",
  "user_id": "DEV01",
  "project_id": "PRJ001",
  "source": "github",
  "event_type": "github.commit.created",
  "timestamp": "2026-12-19T10:30:00Z",
  "metadata": {
    "activity_description": "Code commit"
  }
}
```

| Field | Description | Requirement |
|---|---|---|
| event_id | Unique event identifier | Required |
| user_id | Developer identifier | Required |
| project_id | Associated project | Required in current ingestion model |
| source | Lowercase activity source | Required |
| event_type | Source-specific event category | Required |
| timestamp | Timezone-aware UTC timestamp | Required |
| metadata | Additional source-specific JSON attributes | Defaults to empty object |

The current ActivityEvent model does not include `duration_seconds`. ClickHouse supports this field as nullable. Missing duration values should be stored as NULL until the team agrees on whether to add the field to the ingestion model.

## 5. Proposed Data Pipeline

1. Aditya's Python modules generate mock activity events from the three currently active sources: github, slack and vscode. Jira remains excluded pending team scope agreement.
2. Events are normalized into the common ActivityEvent schema.
3. The ingestion runner extracts events through the mock source client, checks for duplicate event IDs, sorts events by timestamp and builds a unified payload.
4. The unified payload is validated before being written to JSON.
5. Airflow is intended to orchestrate ingestion and processing tasks.
6. Events are handed to ClickHouse's `raw_events` table.
7. Polars validates and transforms raw events.
8. Validated events are loaded into `processed_events`.
9. FastAPI retrieves analytics from processed data.
10. The React dashboard consumes the API responses.

The complete automated end-to-end pipeline is not yet verified.

### 5.1 Verified Ingestion Runner Interface

The callable interface in commit `24edbdf` is:

`run_ingestion()`

Its parameters include:

- `count_per_source`: defaults to 25.
- `seed`: defaults to 42.
- `project_id`: defaults to `COGNI-CORE`.
- `per_page`: defaults to 10.
- `output_path`: defaults to `data/generated/unified_events.json`.
- Optional `end_time` and `generated_at` timestamps.

The runner returns a summary containing:

- `status`
- `output_path`
- `total_count`
- `source_counts`
- `generated_at`

The runner validates the unified payload before writing the JSON file. The callable is designed for use by Airflow or other Python modules; this does not prove that an Airflow DAG or scheduled workflow is implemented.

### 5.2 Verified Payload Validation

The validator checks:

1. Required event fields and non-empty text values.
2. Supported source identifiers.
3. The source prefix of each event type.
4. Valid timezone-aware ISO 8601 timestamps.
5. Dictionary type for metadata.
6. Required unified payload fields.
7. Non-negative total count and reconciliation with the event list.
8. Duplicate event IDs within the unified payload.
9. Per-source counts against actual event counts.

## 6. ClickHouse Integration and Field Mapping

The initial database schema contains:

- `cognistream.raw_events`
- `cognistream.processed_events`

### 6.1 Raw Events Handoff

The ingestion layer must provide:

| Field | Description |
|---|---|
| source | Lowercase source identifier |
| raw_payload | JSON-serialized normalized event |

The `raw_payload` must preserve the normalized event fields as a JSON string.

ClickHouse automatically generates:

- `raw_record_id`
- `ingested_at`

### 6.2 Processed Events Mapping

| Ingestion Field | ClickHouse Column | Handling |
|---|---|---|
| event_id | event_id | Direct mapping |
| user_id | user_id | Direct mapping |
| project_id | project_id | Required by current ingestion model; database column is nullable |
| source | source | Lowercase source value |
| event_type | event_type | Direct mapping |
| timestamp | event_timestamp | Convert to UTC DateTime64 |
| duration_seconds | duration_seconds | NULL when unavailable |
| metadata | metadata | JSON-serialized string |
| — | ingested_at | Database-generated timestamp |

### 6.3 Transformation Requirements

1. Validate required event fields.
2. Parse timestamps and normalize them to UTC.
3. Map ingestion `timestamp` to database `event_timestamp`.
4. Store unavailable duration values as NULL.
5. Serialize metadata dictionaries into JSON strings.
6. Validate source values against the agreed active source list.
7. Detect duplicates using the agreed event ID policy.
8. Preserve raw payloads for traceability.

The exact duplicate-handling strategy and final transformation behavior require integration testing.

## 7. Proposed FastAPI Endpoints

These endpoints are proposed and must be implemented and tested before being considered operational.

| Method | Endpoint | Status | Purpose |
|---|---|---|---|
| GET | `/health` | Implemented and tested | Check backend availability |
| GET | `/health/database` | Implemented; mocked tests passed | Check ClickHouse connectivity |
| GET | `/api/v1/analytics/overview` | Implemented; mocked tests passed | Return total events, active developers and last update |
| GET | `/api/v1/analytics/activity` | Implemented; mocked tests passed | Return daily activity and source totals |
| GET | `/api/v1/analytics/sessions` | Pending | Return activity session summaries |
| GET | `/api/v1/analytics/context-switches` | Pending | Return context-switch activity summaries |

The analytics tests use mocked ClickHouse responses. Live database query execution has not yet been verified.


## 8. Implemented Overview Response Example

```json
{
  "total_events": 1250,
  "active_developers": 8,
  "last_updated": "2026-12-19T18:00:00Z"
}
```

The values are illustrative and are not actual database results.


## 9. Current Error Responses

```json
{
  "detail": "Unsupported source. Use github, slack or vscode."
}
```

## 10. Integration Rules

- All event timestamps must use UTC.
- Source identifiers must use the agreed lowercase naming convention.
- Raw payloads must be serialized as JSON strings.
- ClickHouse-generated fields must not be supplied by the ingestion layer.
- Optional duration values must be handled consistently.
- Raw events must be retained for traceability.
- API responses must use consistent JSON structures.
- Dashboard components must use agreed API response fields.
- Activity metrics are behavioral proxies, not direct measurements or diagnoses of mental states.

## 11. Team Integration Responsibilities

**Aditya**
- Share the exact callable runner interface and required arguments.
- Provide sample normalized JSON events for each active source.
- Confirm source scope and event schema details.

**Manash**
- Confirm ClickHouse schema compatibility.
- Align Polars transformations with the current ingestion schema.
- Confirm timestamp mapping and optional duration handling.
- Support secure database connectivity and ingestion integration.

**Lav**
- Maintain the integration contract.
- Coordinate Airflow pipeline dependencies.
- Develop FastAPI integration.
- Coordinate schema decisions and integration testing.

**Ankush**
- Review API response structures.
- Integrate React components with FastAPI.
- Test dashboard integration and report missing fields.

## 12. Pending Decisions and Dependencies

1. Final confirmation of active source scope and Jira status.
2. Confirmation of project_id requirement.
3. Decision on adding duration_seconds to ActivityEvent.
4. Confirmation of event ID uniqueness and duplicate handling.
5. Exact ingestion runner callable interface and return structure.
6. Final API response fields and query parameters.
7. Secure remote ClickHouse connectivity.
8. Airflow DAG task structure, schedule and retry policy.
9. Authentication and access-control requirements.
10. Dashboard refresh frequency.

## 13. Current Status

This document is an integration draft based on the currently inspected source code, database schema and team updates.

The raw ClickHouse handoff format has been communicated by Manash. Remote database connectivity, automated ingestion into ClickHouse, Airflow orchestration and live dashboard integration remain pending verification.

No proposed endpoint or pipeline stage should be considered complete until implemented and tested.

**Prepared by:** Lav Kumar
**Role:** Team Lead & Data Pipeline Integration Engineer

## 14. Updated Integration Verification — 22 December 2026

This section records the latest database and integration findings communicated by Manash Mandal on 22 December 2026. These findings are later verification evidence and must not be treated as proof that the same integration state existed on 21 December.

### 14.1 ClickHouse Database Verification

Manash reported successful local ClickHouse connectivity with the following configuration:

- ClickHouse version: `25.8.33.6`
- Database: `cognistream`
- Server Tailscale IP: `100.105.31.122`
- Tables verified: `raw_events` and `processed_events`
- Both tables use non-replicated `MergeTree` engines.

The latest database verification reported:

| Verification | Result |
|---|---:|
| Total raw events | 79 |
| Unique raw record IDs | 79 |
| Total processed events | 79 |
| Unique processed event IDs | 79 |
| Latest GitHub events | 25 |
| Latest Slack events | 25 |
| Latest VS Code events | 25 |
| Earlier legacy records | 4 |

The latest export therefore contains 75 events across the three active sources. The total of 79 records includes four earlier records.

These results were reported by Manash. They establish the reported database counts but do not establish remote connectivity from every teammate's device or a fully automated ingestion-to-database workflow.

### 14.2 Verified Table Configuration

The schema inspected on `origin/manash` defines:

**`cognistream.raw_events`**
- `raw_record_id`: UUID generated by ClickHouse.
- `source`: `LowCardinality(String)`.
- `raw_payload`: `String`.
- `ingested_at`: `DateTime64(3, 'UTC')`, generated by ClickHouse.
- Engine: `MergeTree()`.
- Sorting key: `(source, ingested_at, raw_record_id)`.

**`cognistream.processed_events`**
- `event_id`: `String`.
- `user_id`: `String`.
- `project_id`: `Nullable(String)`.
- `source`: `LowCardinality(String)`.
- `event_type`: `LowCardinality(String)`.
- `event_timestamp`: `DateTime64(3, 'UTC')`.
- `duration_seconds`: `Nullable(UInt32)`.
- `metadata`: `String`, defaulting to `'{}'`.
- `ingested_at`: `DateTime64(3, 'UTC')`, generated by ClickHouse.
- Engine: `MergeTree()`.
- Sorting key: `(user_id, event_timestamp, source, event_id)`.

No partition key is configured in the inspected table definitions. No materialized views were indicated in the reported configuration.

### 14.3 Schema Compatibility Assessment

The inspected schema is compatible with the documented normalized event mapping, subject to the following handling:

1. Serialize the normalized event as a JSON string for `raw_payload`.
2. Map ingestion `timestamp` to `event_timestamp`.
3. Normalize timestamps to UTC before insertion.
4. Serialize the metadata dictionary as a JSON string.
5. Store unavailable `duration_seconds` values as `NULL`.
6. Do not supply ClickHouse-generated `raw_record_id` or `ingested_at` values from the ingestion layer.
7. Confirm the final `project_id` nullability policy with the team. The current ingestion model requires it, while the database column permits NULL.

### 14.4 Insertion Idempotency and Retry Safety

Manash reported these ClickHouse settings:

- `insert_deduplicate = 1`
- `insert_deduplication_token` is available.
- `non_replicated_deduplication_window = 0`

Both tables use non-replicated `MergeTree` engines. The application must therefore not rely on native non-replicated MergeTree block deduplication for safe retry handling with the current deduplication-window setting.

**Proposed application-level handling:**

1. Use stable `event_id` values as the processed-event idempotency key.
2. Validate incoming event IDs before insertion.
3. Check existing IDs or maintain a reliable ingestion ledger to prevent duplicate processing.
4. Handle partial batch failures explicitly.
5. Make retries safe without blindly inserting the entire batch again.
6. Test retry and partial-failure behaviour before declaring insertion reliability complete.

The proposed strategy requires implementation and testing. The current table sorting key does not enforce uniqueness on `event_id`.

### 14.5 Remote Connectivity Status

Manash confirmed that his local ClickHouse connection works. However, Docker currently publishes ClickHouse ports only on `127.0.0.1`.

Consequently:
- Local database connectivity is verified on Manash's machine.
- Remote team connectivity is not yet verified.
- Manash reported that Lav's MacBook appeared offline in his latest Tailscale peer list.
- Remote access requires confirmation of Tailscale peer/device sharing and an appropriate ClickHouse network binding.
- The actual remote HTTP or HTTPS endpoint must be tested from another teammate's device.

A successful local connection or TCP port check must not be treated as proof of remote ClickHouse query access.

### 14.6 Remaining Integration Actions

| Action | Owner | Status |
|---|---|---|
| Confirm Tailscale peer visibility and remote access | Lav and Manash | Pending |
| Confirm ClickHouse network binding and remote HTTP/HTTPS endpoint | Manash | Pending |
| Implement application-level event idempotency | Aditya, with Manash | Pending |
| Test partial insertion failures and safe retries | Aditya and Manash | Pending |
| Validate ingestion-to-ClickHouse insertion workflow | Aditya and Manash | Database counts reported; repeatable workflow still needs verification |
| Verify FastAPI analytics against live ClickHouse data | Lav | Pending |
| Connect dashboard to live FastAPI responses | Ankush | Pending |
| Confirm final schema and source-scope decisions | All team members | Pending |

**Verification note:** The 22 December database counts and configuration findings were communicated by Manash. The schema definitions were inspected on `origin/manash`. They have not yet been independently re-executed from Lav's machine. Remote connectivity, safe retry behaviour, and complete automated end-to-end integration remain pending.
