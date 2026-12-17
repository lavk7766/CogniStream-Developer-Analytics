# CogniStream API Integration Contract

**Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics  
**Prepared by:** Lav Kumar  
**Date:** 17 December 2026  
**Status:** Initial Draft – Pending Team Review

## 1. Purpose

This document defines the initial integration contract between Python ingestion, Airflow orchestration, ClickHouse, FastAPI, and the React dashboard.

This is a proposed design and requires team review before implementation is considered finalized.

## 2. Component Responsibilities

| Component | Responsible Member | Responsibility |
|---|---|---|
| Python mock APIs and ingestion | Aditya Singh Bisht | Generate activity events from mock GitHub, Slack, Jira, and VS Code sources. |
| ClickHouse and Polars | Manash Mandal | Store, clean, transform, and prepare activity data for analytics. |
| Airflow and FastAPI integration | Lav Kumar | Orchestrate pipeline execution and expose analytics through API endpoints. |
| React and Tremor dashboard | Ankush Pal | Display analytics using KPI cards and charts. |

## 3. Common Event Schema

All ingestion sources should follow this common structure.

```json
{
  "event_id": "EVT001",
  "user_id": "DEV01",
  "project_id": "PRJ001",
  "source": "github",
  "event_type": "commit",
  "event_timestamp": "2026-12-16T10:30:00Z",
  "duration_seconds": null,
  "metadata": {
    "activity_description": "Code commit"
  }
}
```

| Field | Description |
|---|---|
| event_id | Unique identifier for an activity event. |
| user_id | Developer identifier. |
| project_id | Associated project; nullable if unavailable. |
| source | GitHub, Slack, Jira, or VS Code. |
| event_type | Activity type, such as commit, message, task update, or IDE action. |
| event_timestamp | Event occurrence time in UTC, ISO 8601 format. |
| duration_seconds | Activity duration; nullable if unavailable. |
| metadata | Additional source-specific information. |

## 4. Proposed Data Pipeline

1. Aditya's Python modules generate or collect activity events.
2. Events are validated against the common schema.
3. Airflow schedules and orchestrates ingestion and processing.
4. Raw payloads are stored in ClickHouse `raw_events`.
5. Polars cleans and transforms the events.
6. Validated events are stored in ClickHouse `processed_events`.
7. FastAPI retrieves analytics from processed data.
8. The React dashboard consumes the API responses.

## 5. ClickHouse Integration and Field Mapping

The initial database design prepared by Manash contains two tables:

- `cognistream.raw_events`
- `cognistream.processed_events`

### 5.1 Raw Events

The raw table preserves original event payloads.

| Column | Type | Description |
|---|---|---|
| raw_record_id | UUID | Database-generated record identifier |
| source | LowCardinality(String) | Source application |
| raw_payload | String | Original JSON payload |
| ingested_at | DateTime64(3, 'UTC') | Database ingestion timestamp |

The ingestion layer must serialize each original event as JSON before storing it in `raw_payload`.

### 5.2 Processed Events

| Column | Type | Mapping |
|---|---|---|
| event_id | String | event_id |
| user_id | String | user_id |
| project_id | Nullable(String) | project_id |
| source | LowCardinality(String) | source |
| event_type | LowCardinality(String) | event_type |
| event_timestamp | DateTime64(3, 'UTC') | event_timestamp |
| duration_seconds | Nullable(UInt32) | duration_seconds |
| metadata | String | JSON-serialized metadata |
| ingested_at | DateTime64(3, 'UTC') | Database-generated timestamp |

### 5.3 Data Transformation Requirements

1. Validate required fields before processing.
2. Validate timestamps and normalize them to UTC.
3. Reject negative duration values.
4. Validate that metadata contains valid JSON.
5. Serialize metadata objects into JSON strings before ClickHouse insertion.
6. Detect duplicates using `(source, event_id)`.
7. Handle missing user IDs according to the agreed validation policy.
8. Preserve original payloads in the raw table for traceability.

The current ClickHouse SQL and Polars example are initial drafts. Runtime execution and end-to-end validation remain pending.

## 6. Proposed FastAPI Endpoints

These endpoints are proposals and are not yet confirmed as implemented.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check backend availability. |
| GET | `/api/v1/analytics/overview` | Return overall KPI metrics. |
| GET | `/api/v1/analytics/activity` | Return activity trends. |
| GET | `/api/v1/analytics/sessions` | Return activity session summaries. |
| GET | `/api/v1/analytics/context-switches` | Return context-switch activity summaries. |

## 7. Example Overview Response

```json
{
  "total_events": 1250,
  "active_developers": 8,
  "context_switches": 145,
  "last_updated": "2026-12-16T18:00:00Z"
}
```

The values are illustrative only.

## 8. Standard Error Response

```json
{
  "error": {
    "code": "INTERNAL_SERVER_ERROR",
    "message": "Unable to retrieve analytics data"
  }
}
```

## 9. Integration Rules

- All timestamps must use UTC.
- All ingestion sources must follow the agreed event schema.
- Optional fields must be represented consistently.
- Event identifiers should be unique within their source.
- Duplicate handling must occur in the processing pipeline.
- Raw payloads should be retained for traceability.
- API responses must use consistent JSON structures.
- Dashboard components must use agreed API response fields.
- Activity metrics are behavioral proxies, not direct measurements or diagnoses of mental states.

## 10. Team Integration Responsibilities

**Aditya**
- Share sample event JSON and ingestion module structure.
- Confirm source names and event types.

**Manash**
- Review the common event schema.
- Confirm ClickHouse column compatibility.
- Share database connection and table details.
- Confirm processed table fields with Lav.

**Lav**
- Maintain the integration contract.
- Coordinate Airflow pipeline dependencies.
- Develop FastAPI integration.
- Communicate schema and endpoint changes.

**Ankush**
- Review proposed API response structures.
- Integrate dashboard components with FastAPI.
- Report missing fields or frontend requirements.

## 11. Pending Decisions

- Final approval of the common event schema.
- Confirmation of source-specific event types.
- ClickHouse connection configuration.
- Airflow DAG task structure and schedule.
- Final API response fields and query parameters.
- Authentication and access-control requirements.
- Dashboard refresh frequency.

## 12. Current Status

This document is an initial integration proposal pending review and approval by the project team.

The proposed endpoints and pipeline stages must not be considered implemented until functionality has been tested and verified.