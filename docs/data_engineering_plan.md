# CogniStream - Data Engineering Implementation Plan

## 1. Project Overview

CogniStream is a developer activity analytics platform designed
to identify uninterrupted coding sessions, context switching,
and factors that interrupt developer workflows.

## 2. Data Engineering Objectives

- Design a scalable event data storage architecture.
- Clean and transform developer activity logs.
- Ensure data quality and consistency.
- Develop analytical queries for developer flow-state metrics.
- Support backend and dashboard integration.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| ClickHouse | Analytical database |
| Python | Data processing and integration |
| Polars | Data cleaning and transformation |
| SQL | Analytical queries |
| Apache Airflow | Pipeline orchestration |
| FastAPI | Analytics API integration |

## 4. Data Sources

- GitHub: Commits, pull requests and repository activities.
- Slack: Messages and notification events.
- Jira: Task and ticket activities.
- VS Code / ActivityWatch: Developer activity sessions.

Initial development will use mock or synthetic event data.

## 5. Proposed Data Pipeline

Mock APIs
    -> Python Extraction
    -> Apache Airflow Orchestration
    -> Polars Transformation
    -> ClickHouse Storage
    -> Analytical Queries
    -> FastAPI
    -> React Dashboard

## 6. Proposed Event Schema

| Column | Data Type | Description |
|---|---|---|
| event_id | String | Unique event identifier |
| developer_id | String | Anonymized developer identifier |
| event_timestamp | DateTime64(3, 'UTC') | Event timestamp |
| source | String | Source application |
| event_type | String | Type of developer activity |
| duration_seconds | Nullable(UInt32) | Activity duration, if available |
| metadata | String | Additional event information as JSON |

The schema is preliminary and will be finalized after
coordination with the data ingestion team.

## 7. Data Validation Requirements

- Validate unique event identifiers.
- Detect and remove duplicate events.
- Validate mandatory fields.
- Standardize timestamps to UTC.
- Validate event sources and event types.
- Reject invalid or negative activity durations.
- Handle missing values appropriately.

## 8. Proposed Analytical Metrics

- Total developer activity events.
- Total coding duration.
- Number of detected interruptions.
- Average uninterrupted coding duration.
- Flow blocks of 90 minutes or more.
- Context-switching frequency.
- Estimated context-switching tax.
- Interruption distribution by source.

These metrics represent observable activity patterns,
not direct measurements of cognitive load.

Metric definitions and calculation rules will be finalized
during the analytics implementation phase.

## 9. Week-wise Implementation Plan

### Week 1
- Understand developer event data requirements.
- Research ClickHouse and Polars.
- Prepare the initial database schema.
- Coordinate event schema with the ingestion team.

### Week 2
- Configure ClickHouse.
- Create event storage tables.
- Develop Polars transformation scripts.
- Implement data validation and loading.

### Week 3
- Develop flow-state calculation logic.
- Identify interruption patterns.
- Implement context-switching analytics.
- Validate analytical results.

### Week 4
- Support FastAPI integration.
- Optimize analytical SQL queries.
- Complete testing and documentation.
- Prepare final demonstration evidence.

## 10. Privacy and Data Quality

- Use anonymized developer identifiers.
- Avoid collecting sensitive message contents.
- Use synthetic data during initial development.
- Do not commit API credentials or confidential information.
- Document assumptions and metric limitations.

## 11. Expected Deliverables

- ClickHouse database schema.
- Polars data transformation scripts.
- Analytical SQL queries.
- Data validation tests.
- Flow-state and context-switching metrics.
- Technical documentation.

## 12. Current Status

Date: 15 December 2026

- Repository cloned successfully.
- Individual development branch configured.
- Initial data engineering requirements documented.
- Preliminary database schema proposed.
- Individual role and schema approval pending.