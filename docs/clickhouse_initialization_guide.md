# CogniStream — ClickHouse Database Initialization Guide

## 1. Project Information

- **Project:** CogniStream — Developer Flow-State & Cognitive Load Analytics
- **Prepared by:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Date:** 19 December 2026
- **Status:** Locally implemented and validated
- **Team schema approval:** Pending

## 2. Objective

This guide provides a repeatable procedure for initializing the CogniStream ClickHouse database, creating the required tables, verifying database connectivity, and validating existing data.

The setup is designed to help team members establish consistent local development environments.

## 3. Prerequisites

- Git
- Docker Desktop or Docker Engine
- Docker Compose
- Python
- Python virtual environment
- Project dependencies from requirements.txt

### Validated Environment

| Component | Configuration |
|---|---|
| Operating system | Windows |
| Container platform | Docker Desktop |
| ClickHouse image | clickhouse/clickhouse-server:25.8 |
| ClickHouse version | 25.8.33.6 |
| Container name | cognistream-clickhouse |
| Database | cognistream |
| HTTP port | 8123 |
| Native TCP port | 9000 |

## 4. Database Initialization Files

| File | Purpose |
|---|---|
| docker-compose.yml | ClickHouse container configuration |
| .env.example | Environment variable template |
| database/01_initial_schema.sql | Database and table creation |
| database/02_sample_data.sql | Synthetic sample records |
| database/03_validation_queries.sql | Database validation queries |
| examples/clickhouse_connection_test.py | Python connectivity verification |

## 5. Clone the Repository

```bash
git clone https://github.com/lavk7766/CogniStream-Developer-Analytics.git
cd CogniStream-Developer-Analytics
```

Access the branch containing the approved database implementation. During development, the implementation is available on the manash branch.

```bash
git switch manash
```

Repository access and branch availability are required.

## 6. Configure Environment Variables

For Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

For Linux or macOS:

```bash
cp .env.example .env
```

Configure the following variables in the actual .env file:

```env
CLICKHOUSE_USER=cognistream_user
CLICKHOUSE_PASSWORD=your_password_here
```

Replace the placeholder with a strong, unique password.

The actual .env file must not be committed to GitHub.

## 7. Start ClickHouse

Validate the Docker Compose configuration:

```bash
docker compose config --quiet
```

Start the container:

```bash
docker compose up -d
```

Verify container status:

```bash
docker ps
```

Verify HTTP server readiness:

```powershell
curl.exe http://127.0.0.1:8123/ping
```

For Linux or macOS:

```bash
curl http://127.0.0.1:8123/ping
```

Expected response:

```text
Ok.
```

Wait until the server responds successfully before running database queries.

## 8. Initialize Database and Tables

Copy the schema creation script into the container:

```bash
docker cp database/01_initial_schema.sql cognistream-clickhouse:/tmp/01_initial_schema.sql
```

Execute the schema script:

```bash
docker exec -it cognistream-clickhouse clickhouse-client --user cognistream_user --password --multiquery --queries-file /tmp/01_initial_schema.sql
```

Enter the configured password when prompted.

The script creates the following database and tables if they do not already exist:

- cognistream
- cognistream.raw_events
- cognistream.processed_events

## 9. Raw Event Table Structure

| Column | Data type | Description |
|---|---|---|
| raw_record_id | UUID | Automatically generated record identifier |
| source | LowCardinality(String) | Developer activity source |
| raw_payload | String | Original JSON event |
| ingested_at | DateTime64(3, UTC) | Automatic ingestion timestamp |

Storage engine: MergeTree

Sorting key:

```sql
ORDER BY (source, ingested_at, raw_record_id)
```

## 10. Processed Event Table Structure

| Column | Data type |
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

Storage engine: MergeTree

Sorting key:

```sql
ORDER BY (user_id, event_timestamp, source, event_id)
```

## 11. Verify Database Structure

Connect to ClickHouse:

```bash
docker exec -it cognistream-clickhouse clickhouse-client --user cognistream_user --password
```

Execute:

```sql
SHOW DATABASES;

SHOW TABLES FROM cognistream;

DESCRIBE TABLE cognistream.raw_events;

DESCRIBE TABLE cognistream.processed_events;
```

## 12. Optional Sample Data Loading

The sample data script contains four synthetic events representing:

- GitHub commit
- Slack message
- Jira issue update
- VSCode coding session

Execute the sample script only once on an empty test database.

Check the existing record counts before loading sample data:

```sql
SELECT count() FROM cognistream.raw_events;

SELECT count() FROM cognistream.processed_events;
```

If both tables are empty, exit the ClickHouse client and execute:

```bash
docker cp database/02_sample_data.sql cognistream-clickhouse:/tmp/02_sample_data.sql
```

```bash
docker exec -it cognistream-clickhouse clickhouse-client --user cognistream_user --password --multiquery --queries-file /tmp/02_sample_data.sql
```

The sample insertion script is not idempotent. Repeated execution may introduce duplicate events.

## 13. Python Connectivity Verification

Create and activate a Python virtual environment if required.

Install project dependencies:

```bash
python -m pip install -r requirements.txt
```

Execute:

```bash
python examples/clickhouse_connection_test.py
```

Expected results after loading the synthetic sample records:

```text
ClickHouse connection successful!
ClickHouse Version: 25.8.33.6
Database: cognistream
Raw Records: 4
Processed Records: 4
Database connectivity test: PASS
```

An initialized database without sample data may correctly return zero records.

## 14. Database Validation

Copy the validation script:

```bash
docker cp database/03_validation_queries.sql cognistream-clickhouse:/tmp/03_validation_queries.sql
```

Execute:

```bash
docker exec -it cognistream-clickhouse clickhouse-client --user cognistream_user --password --multiquery --queries-file /tmp/03_validation_queries.sql
```

The script verifies connectivity, table structures, record counts, source coverage, developer activity, duplicate events, required fields and JSON validity.

## 15. Repeatable Schema Initialization

The database creation script uses CREATE IF NOT EXISTS statements.

On 19 December 2026, the schema creation script was executed again against the existing local database.

### Validation Results

| Metric | Before | After |
|---|---:|---:|
| Raw records | 4 | 4 |
| Processed records | 4 | 4 |
| Raw checksum | 9013642195840521190 | 9013642195840521190 |
| Processed checksum | 15082534966940994815 | 15082534966940994815 |

Both table definitions remained unchanged.

The matching record counts and checksums provide strong evidence that existing sample records were preserved.

CREATE IF NOT EXISTS does not automatically migrate or correct incompatible existing table structures.

## 16. Ingestion Compatibility

The ingestion module is expected to supply:

- source
- raw_payload

ClickHouse automatically generates raw_record_id and ingested_at.

The proposed JSON payload includes:

```json
{
    "event_id": "E001",
    "user_id": "DEV01",
    "project_id": "PRJ01",
    "event_type": "commit",
    "timestamp": "2026-12-16T09:00:00Z"
}
```

The duration_seconds field is optional for events without a measurable duration.

### Compatibility Validation Results

- Four synthetic events successfully extracted.
- All four event timestamps successfully converted to UTC.
- All four activity sources represented.
- Zero invalid JSON records.
- VSCode coding duration verified as 5400 seconds.
- Missing duration values correctly returned as NULL.

Integration with the actual ingestion module remains pending.

## 17. Security Guidelines

- Store credentials in the local .env file.
- Never commit actual database passwords.
- Use environment variable references in Docker Compose.
- Keep .env.example limited to placeholders.
- Rotate credentials if they have previously been exposed.
- Keep database ports bound to localhost during local development.
- Configure remote connectivity only after team approval and access-control verification.

## 18. Troubleshooting

### Docker Engine Unavailable

Start Docker Desktop and wait until the engine is running.

### Connection Refused

Verify that the ClickHouse container is running and that port 8123 is available.

### Connection Closed Immediately After Startup

Wait for ClickHouse initialization and verify the HTTP health endpoint before retrying.

### Authentication Failure

Verify that the credentials in the local environment configuration match the configured ClickHouse user.

### Existing Database Preservation

Do not execute docker compose down -v unless intentional deletion of persistent development data is required.

## 19. Current Limitations

- Fresh-environment initialization has not been independently validated as part of the 19 December test.
- Final common event schema approval is pending.
- Actual ingestion module integration is pending.
- Automated raw-to-processed persistence is pending.
- Cross-batch duplicate prevention is pending.
- Remote ClickHouse connectivity is pending.
- Rotation of previously exposed credentials must be confirmed.

## 20. Conclusion

The CogniStream ClickHouse database and initial raw-event table have been implemented and locally validated.

Repeatable schema initialization was tested successfully against the existing database. Record counts, checksums, table structures and connectivity remained consistent.

The database initialization scripts are ready for team review and subsequent ingestion integration.