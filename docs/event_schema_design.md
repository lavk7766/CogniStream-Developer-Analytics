# CogniStream - Developer Activity Event Schema Design

## 1. Objective

The objective of this document is to define a common
event schema for collecting, storing, processing, and
analyzing developer activity data from multiple sources.

## 2. Data Sources

| Source | Expected Activity Data |
|---|---|
| GitHub | Commits, pull requests, and code reviews |
| Slack | Messages and notification events |
| Jira | Ticket updates and task activities |
| VS Code | Coding sessions and application activity |

Initial development will use synthetic or mock data.

## 3. Proposed Database

- Database: ClickHouse
- Database name: cognistream
- Storage engine: MergeTree
- Timestamp standard: UTC
- Timestamp precision: Milliseconds

## 4. Data Architecture

The database will contain two initial tables:

1. raw_events
2. processed_events

The raw table preserves original event payloads.
The processed table stores cleaned and standardized
developer activity records.

## 5. Raw Events Table

Table name: cognistream.raw_events

| Column | Data Type | Description |
|---|---|---|
| raw_record_id | UUID | Unique raw record identifier |
| source | LowCardinality(String) | Source application |
| raw_payload | String | Original JSON event payload |
| ingested_at | DateTime64(3, 'UTC') | Data ingestion timestamp |

### Purpose

- Preserve original event payloads.
- Support data auditing and troubleshooting.
- Enable reprocessing of historical events.
- Retain source-specific event structures.

## 6. Processed Events Table

Table name: cognistream.processed_events

| Column | Data Type | Description |
|---|---|---|
| event_id | String | Source event identifier |
| user_id | String | Anonymized developer identifier |
| project_id | Nullable(String) | Associated project identifier |
| source | LowCardinality(String) | Source application |
| event_type | LowCardinality(String) | Type of developer activity |
| event_timestamp | DateTime64(3, 'UTC') | Actual event timestamp |
| duration_seconds | Nullable(UInt32) | Activity duration when available |
| metadata | String | Additional information in JSON format |
| ingested_at | DateTime64(3, 'UTC') | Data ingestion timestamp |

## 7. Sample Event Payload

The following is a synthetic Slack event:

    {
        "event_id": "EVT001",
        "user_id": "DEV01",
        "project_id": "PRJ001",
        "source": "slack",
        "event_type": "notification_received",
        "event_timestamp": "2026-12-15T10:30:00Z",
        "duration_seconds": null,
        "metadata": {
            "notification_type": "ci_cd_alert"
        }
    }

## 8. Data Validation Rules

| Field | Validation Requirement |
|---|---|
| event_id | Must not be null or empty |
| user_id | Must not be null or empty |
| project_id | Optional |
| source | Must belong to supported data sources |
| event_type | Must contain a valid activity type |
| event_timestamp | Must be a valid UTC timestamp |
| duration_seconds | Must be non-negative or null |
| metadata | Must contain valid JSON |
| ingested_at | Must contain a valid ingestion timestamp |

## 9. Duplicate Handling

Duplicate events will initially be identified using
the combination of source and event_id.

Polars will be used to detect and remove duplicates
during the transformation process.

ClickHouse MergeTree does not automatically enforce
event uniqueness. Cross-batch duplicate handling
must also be implemented in the loading pipeline.

The final event identity rules will be confirmed
with the data ingestion developer.

## 10. Proposed Data Processing Workflow

Mock APIs
    -> Python Extraction
    -> Apache Airflow
    -> Raw Events Table
    -> Polars Transformation
    -> Processed Events Table
    -> SQL Analytics
    -> FastAPI
    -> React Dashboard

## 11. Analytical Use Cases

The processed event table will support:

- Total developer activity events.
- Total coding duration.
- Context-switching frequency.
- Interruption frequency.
- Interruption sources.
- Project-switching patterns.
- Uninterrupted coding sessions.
- Estimated context-switching tax.

These metrics are activity-based indicators and do
not directly measure a developer's mental state.

## 12. Privacy and Security

- Use anonymized developer identifiers.
- Avoid storing sensitive message contents.
- Do not store passwords or API credentials.
- Use synthetic data during initial development.
- Restrict access to developer activity records.

## 13. Implementation Reference

Initial SQL schema:

database/01_initial_schema.sql

## 14. Current Status

Date: 15 December 2026

- Initial event fields identified.
- Raw event table structure designed.
- Processed event table structure designed.
- Preliminary validation rules documented.
- Initial ClickHouse SQL schema drafted.
- Team schema approval pending.
- Database execution and validation pending.