# CogniStream — Rejected Event Handling Strategy

## 1. Project Information

- **Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics
- **Contributor:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Date:** 18 December 2026
- **Development Day:** Day 4
- **Status:** Proposed design
- **Team Approval:** Pending

## 2. Objective

The objective of this document is to define a systematic approach for identifying, isolating, monitoring and managing invalid developer activity events.

The rejection-handling strategy ensures that invalid records do not enter the cleaned data layer or negatively affect downstream analytics.

## 3. Rejected Event Categories

| Category | Description |
|---|---|
| Malformed payload | Incoming payload contains invalid JSON |
| Schema violation | Incoming fields contain incompatible data types |
| Missing required field | Mandatory event information is unavailable |
| Unsupported source | Activity source is not recognized |
| Invalid event type | Event type does not match the approved source mapping |
| Invalid timestamp | Timestamp cannot be parsed or violates the timestamp policy |
| Invalid duration | Duration violates technical or business requirements |
| Duplicate event | Event identity has already been encountered |
| Source mismatch | Payload source differs from the ingestion source |
| Invalid metadata | Metadata does not satisfy the agreed JSON object structure |

## 4. Rejection Handling Architecture

```text
Incoming Developer Activity Events
                 |
                 v
           Raw Data Layer
                 |
                 v
          JSON Extraction
                 |
                 v
          Staging Data Layer
                 |
                 v
            Validation
           /     |     \
          /      |      \
       Valid   Invalid  Duplicate
         |       |         |
         v       v         v
      Cleaned  Quarantine  Duplicate
       Layer    Storage    Monitoring
```

The architecture represents the proposed target workflow.

Malformed payloads should be isolated during JSON extraction, before entering the structured staging DataFrame.

## 5. Proposed Quarantine Storage

A dedicated ClickHouse table may be introduced to store rejected event information.

Proposed table name:

```sql
cognistream.rejected_events
```

### 5.1 Proposed Table Fields

| Column | Proposed Data Type | Purpose |
|---|---|---|
| rejection_id | UUID | Unique rejection identifier |
| raw_record_id | UUID | Reference to the original raw record |
| source | LowCardinality(String) | Activity source |
| event_id | Nullable(String) | Event identifier when available |
| rejection_code | LowCardinality(String) | Standardized rejection category |
| validation_rule_id | String | Associated validation rule |
| rejection_reason | String | Description of the validation failure |
| rejected_at | DateTime64(3, UTC) | Rejection timestamp |
| processing_batch_id | UUID | Identifier of the processing batch |

The original payload should remain in the raw_events table. The rejection record should reference the original payload using raw_record_id to avoid unnecessary data duplication.

This table is proposed for future implementation and has not been created.

## 6. Standardized Rejection Codes

| Rejection Code | Validation Rule | Description |
|---|---|---|
| INVALID_JSON | VR-01 | Payload cannot be decoded |
| INVALID_FIELD_TYPE | Schema policy | Incoming field has an incompatible type |
| MISSING_EVENT_ID | VR-02 | Event identifier is missing or empty |
| MISSING_USER_ID | VR-03 | Developer identifier is missing or empty |
| UNSUPPORTED_SOURCE | VR-04 | Activity source is not supported |
| MISSING_EVENT_TYPE | VR-05 | Event type is missing or empty |
| INVALID_TIMESTAMP | VR-06 | Timestamp is missing or invalid |
| NEGATIVE_DURATION | VR-08 | Duration is below zero |
| DURATION_OUT_OF_RANGE | VR-09 | Duration exceeds the supported range |
| DUPLICATE_EVENT | VR-10 / VR-18 | Duplicate event identity detected |
| EVENT_TYPE_MISMATCH | VR-13 | Event type is incompatible with its source |
| INVALID_CODING_DURATION | VR-14 | Coding session duration violates business policy |
| INVALID_METADATA | VR-16 | Metadata is not a valid JSON object |
| SOURCE_MISMATCH | VR-17 | Payload source differs from ingestion source |

## 7. Example Rejected Event

### 7.1 Incoming Event

```json
{
    "event_id": "E005",
    "user_id": null,
    "project_id": "PRJ01",
    "source": "GitHub",
    "event_type": "commit",
    "timestamp": "2026-12-18T11:00:00Z"
}
```

### 7.2 Expected Rejection Information

```json
{
    "event_id": "E005",
    "source": "GitHub",
    "rejection_code": "MISSING_USER_ID",
    "validation_rule_id": "VR-03",
    "rejection_reason": "Mandatory developer identifier is missing"
}
```

This example illustrates the rejection policy and is not an actual database record.

## 8. Duplicate Event Handling

The proposed logical event identity is:

```text
(source, event_id)
```

Duplicate events should not be counted multiple times in downstream analytics.

The existing Polars transformation removes duplicate events within a DataFrame.

The proposed strategy includes:

- Preserve original duplicate payloads in the raw layer.
- Retain one valid record for each logical event identity.
- Record duplicate counts separately from invalid record counts.
- Identify conflicting payloads sharing the same event identity.
- Establish duplicate protection across processing batches.
- Define deterministic record selection before automated loading.

ClickHouse MergeTree does not automatically enforce uniqueness. Persistent duplicate protection requires additional implementation.

## 9. Reprocessing Strategy

Rejected records may be reconsidered after correcting data quality issues or updating validation rules.

The proposed reprocessing workflow is:

```text
Identify Rejected Record
           |
           v
Investigate Rejection Reason
           |
           v
Correct Data or Validation Logic
           |
           v
Reprocess Through Validation
           |
           v
Perform Duplicate Verification
           |
           v
Load Valid Record into Cleaned Layer
```

Original raw payloads must remain unchanged.

Corrected records should maintain a traceable relationship with their original records.

Reprocessing must not introduce duplicate events into the cleaned layer.

## 10. Data Quality Monitoring

The proposed monitoring metrics include:

| Metric | Purpose |
|---|---|
| total_raw_records | Number of incoming raw records |
| valid_records | Number of accepted records |
| malformed_json_records | Number of payload decoding failures |
| invalid_records | Number of records rejected by validation |
| duplicate_records | Number of duplicate records excluded |
| rejection_rate | Percentage of records rejected |
| rejection_count_by_source | Rejection distribution across activity sources |
| rejection_count_by_rule | Frequency of individual validation failures |
| reprocessed_records | Number of previously rejected records reprocessed |

For a completed processing batch, the proposed reconciliation rule is:

```text
Total Raw Records =
    Valid Records
    + Malformed or Schema-Invalid Records
    + Other Invalid Records
    + Duplicate Records
```

These categories must be mutually exclusive for record-level reconciliation. A record with multiple validation failures must be counted only once in the rejected record total.

Rejection rate should be calculated as:

```text
Rejection Rate (%) =
    Total Invalid Records / Total Raw Records × 100
```

Duplicate records should be monitored separately. Empty batches should be handled without division-by-zero errors.

## 11. Security and Data Privacy

- Do not expose database credentials in rejection logs.
- Avoid recording unnecessary personal information.
- Restrict access to raw and rejected event records.
- Avoid exposing sensitive payload contents in application logs.
- Use raw record references instead of duplicating sensitive payloads.
- Establish appropriate data retention policies before production deployment.

## 12. Existing Implementation Status

| Component | Status |
|---|---|
| Raw payload preservation | Implemented |
| Required field validation | Implemented |
| Source validation | Implemented |
| Timestamp validation | Implemented |
| Duration range validation | Implemented |
| Within-batch duplicate removal | Implemented |
| Aggregate invalid record counts | Implemented |
| Row-level malformed JSON isolation | Pending |
| Individual rejection reasons | Proposed |
| Persistent quarantine table | Proposed |
| Cross-batch duplicate protection | Pending |
| Automated rejected record reprocessing | Proposed |

## 13. Future Implementation Requirements

- Preserve raw_record_id throughout the transformation pipeline.
- Implement row-level JSON decoding and schema error isolation.
- Associate rejected records with standardized validation rule identifiers.
- Finalize source-specific event validation rules.
- Define deterministic duplicate handling.
- Implement persistent rejection storage after team approval.
- Add automated tests for rejected event handling.
- Integrate data quality monitoring with future pipeline orchestration.

## 14. Conclusion

The proposed rejected event handling strategy establishes a controlled mechanism for managing invalid developer activity records.

Separating valid, invalid and duplicate records improves data reliability, traceability and monitoring.

The design extends the existing ClickHouse and Polars implementation while preparing CogniStream for future automated data processing and integration.