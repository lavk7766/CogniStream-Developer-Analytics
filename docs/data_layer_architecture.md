# CogniStream — Data Layer Architecture

## 1. Project Information

- **Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics
- **Contributor:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Date:** 18 December 2026
- **Development Day:** Day 4
- **Status:** Proposed architecture based on locally validated implementation
- **Team Approval:** Pending

## 2. Objective

The objective of this document is to define a structured data architecture for incoming developer activity events.

The architecture separates original data storage, intermediate data transformation and validated data storage into three logical layers:

- Raw Data Layer
- Staging Data Layer
- Cleaned Data Layer

This separation improves data quality, traceability, maintainability and analytics reliability.

## 3. Data Sources

CogniStream is designed to process developer activity events from the following sources:

| Source | Example Activity |
|---|---|
| GitHub | Code commits |
| Slack | Messages sent |
| Jira | Issue updates |
| VSCode | Coding sessions |

Additional event types may be introduced after finalizing the common event schema.

## 4. Data Processing Architecture

```text
GitHub / Slack / Jira / VSCode
              |
              v
      Python Data Ingestion
              |
              v
================================
         RAW DATA LAYER
     ClickHouse: raw_events
================================
              |
              v
================================
       STAGING DATA LAYER
        Polars DataFrame
================================
              |
              v
       Data Validation
          /        \
         /          \
   Valid Events   Invalid Events
        |              |
        v              v
=================  =================
  CLEANED LAYER    Rejection Handling
 processed_events  Proposed Quarantine
=================  =================
        |
        v
 Developer Activity Analytics
        |
        v
 Future FastAPI Integration
        |
        v
 React + Tremor Dashboard
```

## 5. Raw Data Layer

### 5.1 Purpose

The raw layer stores original incoming developer activity events before applying transformations or business validation rules.

It preserves the original payload for debugging, auditing and future reprocessing.

### 5.2 Storage

- Database: ClickHouse
- Database name: cognistream
- Table name: raw_events
- Storage engine: MergeTree

### 5.3 Existing Table Schema

| Column | Data Type | Purpose |
|---|---|---|
| raw_record_id | UUID | Unique raw record identifier |
| source | LowCardinality(String) | Origin of the activity event |
| raw_payload | String | Original incoming payload |
| ingested_at | DateTime64(3, UTC) | Event ingestion timestamp |

### 5.4 Raw Layer Rules

- Preserve the original incoming payload.
- Generate a unique raw record identifier.
- Record the source of each incoming event.
- Maintain the ingestion timestamp in UTC.
- Allow duplicate incoming events for subsequent validation.
- Preserve invalid payloads when they can be safely captured.
- Avoid modifying the original event payload during transformation.

### 5.5 Implementation Status

The raw_events table has been implemented and locally validated.

Four synthetic developer activity records are currently available.

## 6. Staging Data Layer

### 6.1 Purpose

The staging layer converts raw event payloads into structured records before applying final cleaning and validation.

### 6.2 Technology

- Python
- Polars DataFrame

### 6.3 Implementation

The existing transformation module is:

```text
transformations/event_transformer.py
```

The following function performs JSON field extraction:

```python
extract_event_fields()
```

### 6.4 Staging Schema

| Field | Polars Data Type |
|---|---|
| event_id | String |
| user_id | String |
| project_id | String |
| source | String |
| event_type | String |
| event_timestamp | String |
| duration_seconds | Int64 |
| ingested_at | Datetime |

### 6.5 Staging Layer Rules

- Extract fields from raw JSON payloads.
- Convert extracted fields into structured columns.
- Standardize field names.
- Preserve nullable fields before validation.
- Allow duplicate records before deduplication.
- Allow parseable records containing invalid business values.
- Prepare structured records for cleaning and validation.

### 6.6 Storage Strategy

The initial staging layer operates as an in-memory Polars DataFrame.

A separate persistent ClickHouse staging table is not required for the current prototype.

Persistent staging may be introduced if future requirements include large-scale processing, intermediate recovery or additional auditing.

### 6.7 Implementation Status

JSON field extraction has been implemented and validated using four synthetic records.

Robust malformed JSON handling and additional field extraction remain pending.

## 7. Cleaned Data Layer

### 7.1 Purpose

The cleaned layer contains standardized and validated developer activity events suitable for analytics.

### 7.2 Proposed Storage

- Database: ClickHouse
- Database name: cognistream
- Table name: processed_events
- Storage engine: MergeTree

### 7.3 Existing Table Schema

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

### 7.4 Cleaning Implementation

The existing transformation function is:

```python
clean_events()
```

### 7.5 Cleaned Layer Rules

- Reject records with missing required fields.
- Reject empty required identifiers.
- Validate supported activity sources.
- Standardize event timestamps to UTC.
- Reject invalid timestamps.
- Validate duration values.
- Remove unnecessary whitespace.
- Remove duplicate events using source and event_id.
- Preserve optional fields where appropriate.
- Accept only records satisfying the applicable validation policy.

### 7.6 Duplicate Protection

The proposed logical event identity is:

```text
(source, event_id)
```

The existing Polars implementation removes duplicates within the processed DataFrame.

ClickHouse MergeTree does not automatically enforce uniqueness. Additional duplicate protection must be implemented before automated loading into the cleaned table.

### 7.7 Implementation Status

The processed_events table has been created and locally validated with four manually inserted synthetic records.

Polars cleaning and validation functionality has been implemented.

Automated loading from the cleaned DataFrame into the processed_events table remains pending.

## 8. Data Layer Comparison

| Property | Raw | Staging | Cleaned |
|---|---|---|---|
| Data format | Original payload | Structured columns | Validated columns |
| Storage | ClickHouse | Polars DataFrame | ClickHouse |
| Persistence | Permanent | Temporary | Permanent |
| Duplicate handling | Preserved | Allowed | Removal required |
| Invalid data | Preserved where possible | Parseable invalid values allowed | Rejected by validation policy |
| Primary purpose | Data preservation | Data preparation | Analytics readiness |

## 9. Rejected Event Handling

Invalid events should be excluded from the cleaned layer.

A future rejection-handling mechanism should maintain:

- Raw record identifier
- Activity source
- Original payload or secure reference
- Rejection reason
- Validation rule identifier
- Rejection timestamp

The proposed quarantine mechanism will support debugging and controlled reprocessing.

Persistent rejection storage and row-level malformed JSON handling have not yet been implemented.

## 10. Analytics Integration

The cleaned data layer will support developer activity metrics such as:

- Total developer activities
- Unique developers
- Source-wise activity distribution
- Event-type distribution
- Recorded coding duration
- Context-switching indicators
- Flow-state indicators

Baseline developer activity analytics have already been implemented using cleaned Polars DataFrames.

Advanced indicators require additional business rules and validation. They should not be interpreted as direct measurements of cognitive load.

## 11. Local Database Verification

Verification date: 18 December 2026.

| Verification | Result |
|---|---|
| ClickHouse version | 25.8.33.6 |
| Database connectivity | PASS |
| Raw table columns | 4 |
| Processed table columns | 9 |
| Raw records | 4 |
| Processed records | 4 |
| UTC timestamp schema | Verified |
| Database tables | Available |

## 12. Design Decisions and Limitations

- Reuse the existing raw_events table as the raw layer.
- Use an in-memory Polars DataFrame as the initial staging layer.
- Reuse processed_events as the proposed cleaned storage layer.
- Avoid unnecessary database schema changes during architecture definition.
- Preserve existing sample records.
- Implement persistent duplicate protection before automated loading.
- Finalize source-specific event rules with the team.
- Define metadata preservation and timestamp precision handling before integration.
- Finalize quarantine storage and raw-to-cleaned record traceability.

## 13. Conclusion

The proposed three-layer architecture establishes a structured foundation for developer activity data processing in CogniStream.

The raw layer preserves incoming events, the staging layer prepares structured data, and the cleaned layer provides validated records for downstream analytics.

The architecture reuses the existing ClickHouse and Polars implementation while supporting future pipeline integration and scalability.