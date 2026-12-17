# CogniStream - ClickHouse Setup and Validation Report

## 1. Project Information

- Project: CogniStream - Developer Flow-State and
  Cognitive Load Analytics
- Contributor: Manash Mandal
- Role: Data Engineer & Analytics Developer
- Assigned Task Date: 16 December 2026
- Implementation and Validation Date: 17 December 2026
- GitHub Branch: manash

## 2. Objective

The objective is to establish the initial ClickHouse
database environment for storing and analyzing
developer activity events.

## 3. Technology Stack

| Technology | Version / Purpose |
|---|---|
| Docker | 29.9.2 |
| Docker Compose | 5.6.1 |
| WSL | Version 2 |
| ClickHouse | 25.8.33.6 |
| Python | 3.13.14 |
| ClickHouse Connect | 1.14.0 |
| Python Dotenv | 1.2.4 |
| Polars | Data cleaning and transformation |

## 4. Database Configuration

- Container: cognistream-clickhouse
- Database: cognistream
- Host: localhost
- HTTP Port: 8123
- Native Port: 9000
- Storage: Persistent Docker volumes
- Authentication: Environment-based credentials

Actual database credentials are excluded from
version control using .gitignore.

## 5. Database Architecture

Developer Activity Sources
    -> Raw Events Table
    -> Proposed Polars Transformation
    -> Processed Events Table
    -> SQL Analytics
    -> Future Dashboard Integration

## 6. Database Tables

### Raw Events

Table: cognistream.raw_events

Purpose: Store original developer activity payloads.

| Column | Data Type |
|---|---|
| raw_record_id | UUID |
| source | LowCardinality(String) |
| raw_payload | String |
| ingested_at | DateTime64(3, UTC) |

### Processed Events

Table: cognistream.processed_events

Purpose: Store structured developer activity records.

| Column | Data Type |
|---|---|
| event_id | String |
| user_id | String |
| project_id | Nullable(String) |
| source | LowCardinality(String) |
| event_type | LowCardinality(String) |
| event_timestamp | DateTime64(3, UTC) |
| duration_seconds | Nullable(UInt32) |
| metadata | String |
| ingested_at | DateTime64(3, UTC) |

Both tables use the MergeTree storage engine.

## 7. Sample Data

Four synthetic developer activity events were
manually inserted into each table.

| Event ID | User ID | Source | Event Type |
|---|---|---|---|
| E001 | DEV01 | GitHub | commit |
| E002 | DEV01 | Slack | message_sent |
| E003 | DEV02 | Jira | issue_updated |
| E004 | DEV02 | VSCode | coding_session |

## 8. Validation Results

| Validation | Result | Status |
|---|---|---|
| Server startup | Successful | PASS |
| Database creation | Successful | PASS |
| Authentication | Successful | PASS |
| SQL connectivity | Successful | PASS |
| Raw table creation | Successful | PASS |
| Processed table creation | Successful | PASS |
| Raw records | 4 | PASS |
| Processed records | 4 | PASS |
| Developer count | 2 | PASS |
| Coding duration | 90 minutes | PASS |
| Duplicate event groups | 0 | PASS |
| Invalid required fields | 0 | PASS |
| Invalid JSON records | 0 | PASS |
| Python connectivity | Successful | PASS |

## 9. Python Connectivity Test

The Python application successfully connected
to ClickHouse using the clickhouse-connect library.

Observed output:

    ClickHouse connection successful!
    ClickHouse Version: 25.8.33.6
    Database: cognistream
    Raw Records: 4
    Processed Records: 4
    Database connectivity test: PASS

## 10. Polars Practical Validation

A basic Polars data-cleaning example was
previously implemented and tested.

- Original records: 4
- Valid records: 2
- Duplicate records removed: 1
- Missing user ID records removed: 1

The practical successfully demonstrated duplicate
removal and missing-value handling.

## 11. Security and Configuration

- Database credentials stored in .env.
- Actual credentials excluded from Git.
- Database ports restricted to localhost.
- Persistent Docker volumes configured.
- Environment configuration template provided.

## 12. Implementation Files

- docker-compose.yml
- .env.example
- requirements.txt
- database/01_initial_schema.sql
- database/02_sample_data.sql
- database/03_validation_queries.sql
- examples/clickhouse_connection_test.py
- examples/polars_event_cleaning.py

## 13. Current Limitations

- Sample records are synthetic.
- Raw and processed records were inserted manually.
- Automated Polars transformation is pending.
- MergeTree does not enforce event ID uniqueness.
- Team schema approval is pending.
- Ingestion and dashboard integration are pending.
- Coding duration alone does not establish flow state.

## 14. Next Steps

- Coordinate event schema with the ingestion developer.
- Integrate Python ingestion with ClickHouse.
- Implement automated Polars transformations.
- Add data quality and duplicate-handling mechanisms.
- Develop initial developer activity analytics.

## 15. Conclusion

The initial ClickHouse database environment was
successfully implemented and locally validated.

Database creation, table creation, sample data
insertion, SQL analytics and Python connectivity
were successfully demonstrated.