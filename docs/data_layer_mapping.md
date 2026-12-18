# CogniStream — Data Layer Mapping

## 1. Project Information

- **Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics
- **Contributor:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Date:** 18 December 2026
- **Development Day:** Day 4
- **Status:** Initial data mapping defined
- **Team Approval:** Pending

## 2. Objective

The objective of this document is to define field-level mappings between the raw, staging and cleaned data layers.

The mapping ensures consistent field names, compatible data types and reliable data transformation throughout the CogniStream data processing pipeline.

## 3. Data Transformation Flow

```text
Incoming Developer Activity Event
                |
                v
      ClickHouse raw_events
                |
                v
       Raw Payload Retrieval
                |
                v
       Polars JSON Extraction
                |
                v
        Staging DataFrame
                |
                v
      Cleaning and Validation
                |
                v
        Cleaned DataFrame
                |
                v
  ClickHouse processed_events
       (Automated loading pending)
                |
                v
      Developer Activity Analytics
```

## 4. Incoming Event Example

The following synthetic VSCode event demonstrates the proposed common incoming event structure.

```json
{
    "event_id": "E004",
    "user_id": "DEV02",
    "project_id": "PRJ01",
    "source": "VSCode",
    "event_type": "coding_session",
    "timestamp": "2026-12-18T10:30:00Z",
    "duration_seconds": 5400,
    "metadata": {}
}
```

This example is provided for mapping documentation and should not be inserted into the existing sample database.

## 5. Incoming Event to Raw Layer Mapping

| Incoming Information | Raw Table Column | ClickHouse Data Type | Mapping Rule |
|---|---|---|---|
| System-generated identifier | raw_record_id | UUID | Generate unique raw record identifier |
| Activity source | source | LowCardinality(String) | Store source supplied by ingestion |
| Complete incoming event | raw_payload | String | Preserve original payload |
| Ingestion time | ingested_at | DateTime64(3, UTC) | Generate ingestion timestamp |

The raw layer preserves the original event payload without applying business transformations.

## 6. Raw to Staging Layer Mapping

| Raw Input | Staging Field | Polars Data Type | Transformation |
|---|---|---|---|
| raw_payload.event_id | event_id | String | Extract JSON field |
| raw_payload.user_id | user_id | String | Extract JSON field |
| raw_payload.project_id | project_id | String | Extract optional JSON field |
| raw_events.source | source | String | Retrieve source column |
| raw_payload.event_type | event_type | String | Extract JSON field |
| raw_payload.timestamp | event_timestamp | String | Extract and rename |
| raw_payload.duration_seconds | duration_seconds | Int64 | Extract nullable duration |
| raw_events.ingested_at | ingested_at | Datetime | Preserve ingestion timestamp |

### Additional Proposed Staging Fields

| Raw Input | Proposed Staging Field | Purpose |
|---|---|---|
| raw_events.raw_record_id | raw_record_id | Record traceability |
| raw_payload.source | payload_source | Source consistency validation |
| raw_payload.metadata | metadata | Preserve additional event information |

The additional staging fields are proposed and are not currently retained by the existing extraction function.

## 7. Staging to Cleaned Layer Mapping

| Staging Field | Cleaned Field | Target ClickHouse Type | Transformation |
|---|---|---|---|
| event_id | event_id | String | Trim whitespace and validate |
| user_id | user_id | String | Trim whitespace and validate |
| project_id | project_id | Nullable(String) | Preserve optional identifier |
| source | source | LowCardinality(String) | Validate supported source |
| event_type | event_type | LowCardinality(String) | Validate required event type |
| event_timestamp | event_timestamp | DateTime64(3, UTC) | Parse and standardize to UTC |
| duration_seconds | duration_seconds | Nullable(UInt32) | Validate range and cast |
| metadata | metadata | String | Serialize JSON object; proposed |
| ingested_at | ingested_at | DateTime64(3, UTC) | Preserve original ingestion time |

The existing Polars transformation implements the core field cleaning and validation operations.

Metadata extraction, timestamp precision conversion and automated ClickHouse loading remain pending.

## 8. Data Type Standardization

| Field | Incoming Type | Staging Type | Cleaned Polars Type |
|---|---|---|---|
| event_id | String | String | String |
| user_id | String | String | String |
| project_id | String or null | String | String |
| source | String | String | String |
| event_type | String | String | String |
| timestamp | ISO 8601 String | String | Datetime(us, UTC) |
| duration_seconds | Integer or null | Int64 | UInt32 |
| ingested_at | Database timestamp | Datetime(us) | Datetime(us) |

The current Polars event timestamp uses microsecond precision, while ClickHouse uses millisecond precision.

Before automated loading, the conversion policy must explicitly handle precision differences and ensure UTC consistency for ingestion timestamps.

## 9. Required and Optional Field Mapping

### Required Fields

- event_id
- user_id
- source
- event_type
- event_timestamp

Records containing missing or invalid required fields must be excluded from the cleaned layer.

### Optional Fields

- project_id
- metadata

### Conditional Fields

- duration_seconds

Duration may be null for events that do not require it.

A positive duration requirement for coding sessions is proposed and requires team approval.

### System-Generated Fields

- raw_record_id
- ingested_at

These fields are generated or recorded during raw data ingestion.

## 10. Example Transformation

### Before Cleaning

| Field | Value |
|---|---|
| event_id | " E004 " |
| user_id | " DEV02 " |
| project_id | PRJ01 |
| source | VSCode |
| event_type | coding_session |
| event_timestamp | 2026-12-18T10:30:00Z |
| duration_seconds | 5400 |

### After Cleaning

| Field | Value |
|---|---|
| event_id | E004 |
| user_id | DEV02 |
| project_id | PRJ01 |
| source | VSCode |
| event_type | coding_session |
| event_timestamp | 2026-12-18 10:30:00 UTC |
| duration_seconds | 5400 |

The transformation removes unnecessary whitespace, standardizes the timestamp and validates the duration value.

## 11. Duplicate Event Mapping

The proposed logical event identity is:

```text
(source, event_id)
```

Example:

| Source | Event ID | Expected Result |
|---|---|---|
| GitHub | E001 | Retain |
| GitHub | E001 | Duplicate |
| Slack | E001 | Retain as separate source event |

This approach allows different sources to use the same event identifier without treating them as identical events.

The current implementation supports within-batch duplicate removal.

Cross-batch duplicate protection and deterministic handling of conflicting payloads remain pending.

## 12. Cleaned Layer to Analytics Mapping

| Cleaned Field | Analytics Usage |
|---|---|
| event_id | Event counting and logical identity |
| user_id | Developer-wise activity aggregation |
| project_id | Project-wise activity aggregation |
| source | Source-wise activity distribution |
| event_type | Activity classification |
| event_timestamp | Chronological and time-based analysis |
| duration_seconds | Recorded coding duration |
| metadata | Future source-specific analytics |
| ingested_at | Data freshness and ingestion monitoring |

## 13. Integration Responsibilities

| Component | Responsible Role |
|---|---|
| Incoming event generation | Python & API Data Ingestion Developer |
| Raw event storage | Data Engineering and Ingestion Developers |
| Staging transformation | Data Engineer & Analytics Developer |
| Cleaning and validation | Data Engineer & Analytics Developer |
| Cleaned event loading | Data Engineer & Analytics Developer |
| Pipeline and API integration | Team Lead and Pipeline Integration Engineer |
| Dashboard visualization | Frontend & BI Dashboard Developer |

The final integration responsibilities and event contract should be confirmed with the team lead.

## 14. Implementation Status

| Mapping Component | Status |
|---|---|
| Raw event retrieval | Implemented |
| JSON field extraction | Implemented |
| Timestamp field renaming | Implemented |
| Required field validation | Implemented |
| Whitespace standardization | Implemented |
| UTC event timestamp conversion | Implemented |
| Duration type conversion | Implemented |
| Within-batch duplicate removal | Implemented |
| Raw record traceability across layers | Proposed |
| Metadata preservation | Pending |
| Payload source consistency validation | Proposed |
| Timestamp precision handling for database loading | Pending |
| Automated cleaned event loading | Pending |
| Cross-batch duplicate protection | Pending |

## 15. Integration Requirements

Before automated pipeline integration, the team should finalize:

- Common incoming event schema.
- Supported source and event-type mappings.
- Event identity and duplicate protection policy.
- Consistent developer identifiers across activity sources.
- Metadata structure and preservation rules.
- UTC timestamp and precision conversion policy.
- Coding duration business requirements.
- Rejected event storage and traceability.
- Automated loading into the cleaned ClickHouse table.

## 16. Conclusion

The defined data layer mapping establishes a consistent relationship between incoming developer activity events, raw ClickHouse records, structured Polars DataFrames and validated cleaned records.

The mapping reuses existing functionality while identifying the additional requirements necessary for reliable automated pipeline integration.