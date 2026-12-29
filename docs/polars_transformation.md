# CogniStream — Polars Transformation and Developer Activity Analytics

## 1. Project Information

- **Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics
- **Contributor:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Implementation Date:** 17 December 2026
- **Status:** Implemented and locally validated

## 2. Objective

The objective of this implementation is to retrieve raw developer activity events from ClickHouse, transform JSON payloads into structured records, apply data cleaning and validation rules, and generate baseline developer activity metrics using Polars.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data transformation and analytics |
| ClickHouse | Developer activity data storage |
| Polars | Data cleaning, transformation and aggregation |
| ClickHouse Connect | Python database connectivity |
| Python-dotenv | Environment-based credential configuration |
| Unittest | Automated validation testing |
| Docker | Local ClickHouse deployment |

## 4. Data Processing Architecture

```text
ClickHouse raw_events
        |
        v
Python Database Connectivity
        |
        v
Raw Event Retrieval
        |
        v
Polars JSON Field Extraction
        |
        v
Data Cleaning and Validation
        |
        v
Cleaned Polars DataFrame
        |
        v
Local Parquet Dataset
        |
        v
Parquet Reload and Verification
        |
        v
Developer Activity Analytics

```

## 5. Raw Event Retrieval

The transformation module retrieves raw developer activity records from the ClickHouse raw_events table.

A total of 79 raw records were successfully retrieved from ClickHouse and passed to the JSON extraction stage.

## 6. JSON Field Extraction

Raw JSON payloads are converted into structured Polars DataFrames using an explicitly defined schema.

The structured DataFrame contains the following fields:

| Field | Data Type After Cleaning |
|---|---|
| event_id | String |
| user_id | String |
| project_id | String, nullable |
| source | String |
| event_type | String |
| event_timestamp | Datetime, UTC |
| duration_seconds | UInt32, nullable |
| ingested_at | Datetime |

All four sample JSON records were successfully transformed into structured records.

## 7. Data Cleaning and Validation

The following validation rules have been implemented:

- Removal of unnecessary whitespace.
- Rejection of missing required fields.
- Rejection of empty required identifiers.
- Validation of supported activity sources.
- Conversion of event timestamps into UTC datetime values.
- Rejection of invalid timestamps.
- Rejection of negative durations.
- Rejection of durations outside the UInt32 range.
- Preservation of nullable duration values.
- Duplicate removal using source and event_id.

Supported activity sources currently include GitHub, Slack, Jira and VSCode.

These validation rules remain subject to the final team integration contract.


## 8. Data Quality Results

| Metric | Result |
|---|---:|
| Original records retrieved | 79 |
| Structured records | 79 |
| Valid cleaned records | 79 |
| Invalid records removed | 0 |
| Duplicate records removed | 0 |
| Total records removed | 0 |
| Record retention | 100% |

All 79 retrieved records passed the implemented cleaning and validation rules.

## 9. Automated Unit Testing

Thirteen automated unit tests were implemented using Python's unittest framework.

| Test Case | Result |
|---|---|
| Valid event acceptance | PASS |
| Duplicate event removal | PASS |
| Missing user ID | PASS |
| Empty event ID | PASS |
| Invalid activity source | PASS |
| Invalid timestamp | PASS |
| Negative duration | PASS |
| Duration outside supported range | PASS |
| Nullable duration | PASS |
| Valid coding duration | PASS |
| Whitespace cleaning | PASS |
| UTC timestamp conversion | PASS |
| Parquet save and reload verification | PASS |

**Full project test suite:** 137 passed

**Test success rate:** 100%

**Total tests:** 13

**Passed:** 13

**Failed:** 0

**Test success rate:** 100%

## 10. Developer Activity Analytics

The analytics module generates baseline metrics from the cleaned Polars DataFrame.

### 10.1 Overall Activity Metrics

| Metric | Result |
|---|---:|
| Total developer activities | 4 |
| Unique developers | 2 |
| Activity sources | 4 |
| Unique projects | 1 |
| Coding sessions | 1 |
| Total coding minutes | 90 |


### 10.2 Activities by Developer

| Developer | Total Activities | Active Sources |
|---|---:|---:|
| DEV01 | 2 | 2 |
| DEV02 | 2 | 2 |

### 10.3 Activities by Source

| Source | Total Events |
|---|---:|
| GitHub | 1 |
| Jira | 1 |
| Slack | 1 |
| VSCode | 1 |

### 10.4 Activities by Event Type

| Event Type | Total Events |
|---|---:|
| commit | 1 |
| message_sent | 1 |
| issue_updated | 1 |
| coding_session | 1 |

### 10.5 Coding Duration by Developer

| Developer | Coding Sessions | Coding Seconds | Coding Minutes |
|---|---:|---:|---:|
| DEV02 | 1 | 5400 | 90 |

## 10.6 Parquet Dataset Generation

The cleaned Polars DataFrame is saved locally as a Parquet file.

**Output location:**

`data/processed/cleaned_developer_events.parquet`

The pipeline performs the following operations:

- Creates the processed data directory if it does not exist.
- Saves the cleaned DataFrame in Parquet format.
- Reloads the saved Parquet file using Polars.
- Verifies the saved record count.
- Checks for duplicate records using source and event_id.
- Compares the saved schema with the original cleaned DataFrame schema.

### Parquet Verification Results

| Metric | Result |
|---|---:|
| Saved records | 79 |
| Duplicate records | 0 |
| Schema matches | True |
| Verification status | PASS |

The Parquet output is generated locally. The original ClickHouse raw_events and processed_events tables are not modified by this transformation execution.

## 11. Implementation Files

```text
transformations/
    __init__.py
    event_transformer.py

analytics/
    __init__.py
    developer_activity_analytics.py

tests/
    test_event_transformer.py

docs/
    polars_transformation.md
    evidence/
```

## 12. Validation Evidence

The following execution evidence files are maintained in the docs/evidence directory:

- clickhouse_connection_output_2026-12-17.txt
- polars_cleaning_output_2026-12-17.txt
- raw_event_retrieval_2026-12-17.txt
- json_extraction_output_2026-12-17.txt
- event_transformation_output_2026-12-17.txt
- unit_testing_output_2026-12-17.txt
- developer_activity_analytics_2026-12-17.txt

## 13. Execution Commands

Run the transformation module:

```bash
python transformations/event_transformer.py
```

Run automated unit tests:

```bash
python -m unittest discover -s tests -p "test_event_transformer.py" -v
```

Run developer activity analytics:

```bash
python -m analytics.developer_activity_analytics
```

## 14. Current Limitations

- Earlier transformation tests used synthetic developer activity records; the latest execution also        validated 79 records retrieved from ClickHouse.
- The current transformation pipeline operates in read-only mode.
- Reusable ClickHouse database loading and validation task interfaces have been implemented; Airflow DAG deployment and scheduling remain pending.
- Malformed JSON handling requires further implementation.
- Analytics-specific unit tests are pending.
- Final event-type validation depends on the agreed integration contract.
- Coding duration alone does not establish developer flow state or cognitive load.
- Context-switching and flow-state analytics are pending.

## 15. Next Steps

- Coordinate the common event schema with the ingestion developer and team lead.
- Integrate generated developer activity events.
- Implement malformed JSON handling and additional validation.
- Integrate reusable ClickHouse loading and validation task interfaces into an Airflow DAG.
- Validate Airflow DAG execution and scheduling.
- Expand automated analytics testing.
- Prepare context-switching and flow-state metrics.
- Support future FastAPI and dashboard integration.

## 16. Conclusion

The Polars-based data transformation and developer activity analytics modules have been implemented and locally validated.

The transformation pipeline retrieves raw ClickHouse records, extracts structured JSON fields, applies cleaning and validation rules, and saves the cleaned dataset as a local Parquet file.

All 13 transformation unit tests passed successfully. The complete project test suite also passed with 137 tests.

The latest execution successfully processed 79 ClickHouse records, with zero invalid records and zero duplicates removed. Parquet verification confirmed 79 saved records, no duplicate records, and matching schemas.

This implementation provides a foundation for further pipeline integration and advanced developer activity analytics.