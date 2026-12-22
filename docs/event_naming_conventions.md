# CogniStream — Event Naming Conventions

**Project:** CogniStream Developer Analytics
**Prepared by:** Lav Kumar
**Original preparation date:** 20 December 2026
**Review updated:** 22 December 2026
**Status:** Proposed — Pending Team Approval

## 1. Supported Ingestion Sources

The mock ingestion runner in Aditya's commit `24edbdf` invokes generators for:

- `github`
- `slack`
- `jira`
- `vscode`

All four values are supported by the current Source enum and mock runner. Whether Jira remains in the final product scope requires team confirmation.

## 2. Common ActivityEvent Structure

The current ActivityEvent model defines:

| Field | Data Type | Required | Description |
|---|---|---|---|
| event_id | String | Yes | Unique event identifier |
| user_id | String | Yes | Developer identifier |
| source | Source enum / string | Yes | Supported lowercase source identifier |
| event_type | String | Yes | Source-specific event category |
| timestamp | Timezone-aware datetime | Yes | Event occurrence timestamp |
| project_id | String | Yes | Associated project |
| metadata | Dictionary | Yes in serialized events | Python model defaults to an empty dictionary when omitted during construction |

The current ActivityEvent model does not contain `duration_seconds`. ClickHouse has a nullable duration field, but the ingestion model does not currently populate it.

## 3. Naming and Validation Rules

1. Use lowercase source identifiers: `github`, `slack`, `jira` and `vscode`.
2. Use source-prefixed event types. For example, a GitHub event type must start with `github.`.
3. Use timezone-aware timestamps.
4. Normalize event timestamps to UTC.
5. Serialize timestamps as ISO 8601 strings ending in `Z` in the JSON output.
6. Keep `event_id`, `user_id`, `event_type` and `project_id` as non-empty strings.
7. Use a dictionary for metadata; default to an empty dictionary when metadata is omitted during deserialization.
8. Reject unsupported source values.
9. Reject duplicate event IDs within a unified payload.
10. Validate source counts and total event count against the actual event list.

## 4. Database Field Mapping

| Ingestion Field | ClickHouse Processed Field |
|---|---|
| event_id | event_id |
| user_id | user_id |
| project_id | project_id |
| source | source |
| event_type | event_type |
| timestamp | event_timestamp |
| metadata | metadata |
| duration_seconds | Not currently supplied by ActivityEvent |

The transformation layer maps ingestion `timestamp` to ClickHouse `event_timestamp`.

Metadata dictionaries must be JSON-serialized before insertion into ClickHouse.

ClickHouse generates `raw_record_id` and `ingested_at` for raw event records.

## 5. Raw Events Handoff

The raw table handoff uses:

| Field | Description |
|---|---|
| source | Lowercase activity source |
| raw_payload | JSON-serialized normalized event |

The serialized raw payload should preserve all normalized ActivityEvent fields.

## 6. Unified Ingestion Payload

The runner builds a unified payload with:

| Field | Description |
|---|---|
| generated_at | UTC timestamp for payload generation |
| total_count | Total number of events |
| source_counts | Event count for each supported source |
| events | List of normalized ActivityEvent dictionaries |

The default runner configuration generates 25 mock events per source and writes the unified output to `data/generated/unified_events.json`.

## 7. Pending Integration Decisions

1. Confirm whether Jira remains in the final product scope.
2. Confirm that `project_id` remains mandatory.
3. Decide whether `duration_seconds` should be added to ActivityEvent and define its source or calculation.
4. Agree on event ID uniqueness and database-level duplicate handling.
5. Approve the final event naming conventions.
6. Confirm the ClickHouse transformation and insertion behavior through integration testing.

## 8. Evidence

- Aditya's common schema: `ingestion/common/schema.py` — commit `24edbdf`.
- Aditya's ingestion runner: `ingestion/runner.py` — commit `24edbdf`.
- Aditya's payload validation: `ingestion/common/validation.py` — commit `24edbdf`.
- Manash's ClickHouse schema: `database/01_initial_schema.sql`.
- Manash's database handoff and validation evidence: 18 December commit `38fbde9`.

**Prepared by:** Lav Kumar
**Role:** Team Lead & Data Pipeline Integration Engineer
