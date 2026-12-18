# CogniStream — Incoming Event Schema and Validation Rules

## 1. Project Information

- **Project:** CogniStream – Developer Flow-State & Cognitive Load Analytics
- **Contributor:** Manash Mandal
- **Role:** Data Engineer & Analytics Developer
- **Date:** 18 December 2026
- **Development Day:** Day 4
- **Status:** Initial validation policy defined
- **Team Approval:** Pending

## 2. Objective

The objective of this document is to define a common incoming event schema and establish validation rules for developer activity data collected from multiple sources.

These rules are designed to improve data consistency, accuracy, completeness and reliability before records are used for downstream analytics.

## 3. Supported Activity Sources

| Source | Initial Event Type | Description |
|---|---|---|
| GitHub | commit | Developer code commit |
| Slack | message_sent | Communication activity |
| Jira | issue_updated | Project issue update |
| VSCode | coding_session | Recorded coding activity |

These event types represent the currently validated synthetic examples. The final supported event types will be agreed upon with the ingestion developer and team lead.

## 4. Common Incoming Event Schema

| Field | Expected Type | Required | Description |
|---|---|---|---|
| event_id | String | Yes | Source-specific event identifier |
| user_id | String | Yes | Developer identifier |
| project_id | String | No | Associated project identifier |
| source | String | Yes | Origin of the activity |
| event_type | String | Yes | Type of developer activity |
| timestamp | ISO 8601 String | Yes | Time when the activity occurred |
| duration_seconds | Integer | Conditional | Recorded activity duration |
| metadata | JSON Object | No | Additional event information |

The source field may be supplied through the ingestion envelope or the event payload, depending on the final integration contract.

The current implementation obtains the source from the ClickHouse raw_events table.

## 5. Example Incoming Events

### 5.1 GitHub Event

```json
{
    "event_id": "E001",
    "user_id": "DEV01",
    "project_id": "PRJ01",
    "source": "GitHub",
    "event_type": "commit",
    "timestamp": "2026-12-18T09:00:00Z",
    "duration_seconds": null,
    "metadata": {}
}
```

### 5.2 Slack Event

```json
{
    "event_id": "E002",
    "user_id": "DEV01",
    "project_id": "PRJ01",
    "source": "Slack",
    "event_type": "message_sent",
    "timestamp": "2026-12-18T09:30:00Z",
    "duration_seconds": null,
    "metadata": {}
}
```

### 5.3 Jira Event

```json
{
    "event_id": "E003",
    "user_id": "DEV02",
    "project_id": "PRJ01",
    "source": "Jira",
    "event_type": "issue_updated",
    "timestamp": "2026-12-18T10:00:00Z",
    "duration_seconds": null,
    "metadata": {}
}
```

### 5.4 VSCode Event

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

These examples are synthetic and are intended for schema definition. They are not new database insertion records.

## 6. Validation Rule Catalogue

| Rule ID | Validation Rule | Implementation Status |
|---|---|---|
| VR-01 | Payload must contain valid JSON | Partial |
| VR-02 | Event ID must not be null or empty | Implemented |
| VR-03 | User ID must not be null or empty | Implemented |
| VR-04 | Source must belong to supported sources | Implemented |
| VR-05 | Event type must not be null or empty | Implemented |
| VR-06 | Event timestamp must be valid | Implemented |
| VR-07 | Event timestamp must be standardized to UTC | Implemented |
| VR-08 | Duration must not be negative | Implemented |
| VR-09 | Duration must not exceed UInt32 limits | Implemented |
| VR-10 | Duplicate events must be removed | Implemented within DataFrame |
| VR-11 | Unnecessary whitespace must be removed | Implemented |
| VR-12 | Project ID may be nullable | Supported |
| VR-13 | Event type must match the activity source | Proposed |
| VR-14 | Coding sessions must contain a positive duration | Proposed |
| VR-15 | Rejected events must have identifiable rejection reasons | Proposed |
| VR-16 | Metadata must be a valid JSON object when provided | Proposed |
| VR-17 | Payload source must match the ingestion source when both exist | Proposed |
| VR-18 | Cleaned table loading must prevent cross-batch duplicates | Proposed |

## 7. Detailed Validation Rules

### 7.1 Payload Validation

Incoming payloads should contain valid JSON objects.

Malformed JSON and incompatible field types should be isolated without interrupting the processing of other valid events.

The current Polars implementation supports structured JSON decoding, but row-level malformed JSON isolation remains pending.

### 7.2 Required Field Validation

The following fields must contain valid, non-empty values:

- event_id
- user_id
- source
- event_type
- timestamp

Records with missing mandatory fields must not enter the cleaned layer.

### 7.3 Source Validation

The currently supported sources are:

```text
GitHub
Slack
Jira
VSCode
```

Unsupported sources must be excluded from the cleaned layer.

Source naming conventions must be finalized with the ingestion developer.

### 7.4 Event-Type Validation

The initial proposed source-to-event mapping is:

| Source | Event Type |
|---|---|
| GitHub | commit |
| Slack | message_sent |
| Jira | issue_updated |
| VSCode | coding_session |

The current implementation checks whether event_type is present and non-empty.

Source-specific event-type validation remains pending team approval.

### 7.5 Timestamp Validation

Incoming timestamps should follow ISO 8601 format and include timezone information.

Example:

```text
2026-12-18T09:00:00Z
```

Valid timestamps must be converted into UTC datetime values.

Invalid timestamps must be rejected.

The cleaned ClickHouse table stores event timestamps using:

```sql
DateTime64(3, 'UTC')
```

Timestamp precision and ingestion timestamp timezone handling must be finalized before automated database loading.

### 7.6 Duration Validation

The existing ClickHouse duration column uses:

```sql
Nullable(UInt32)
```

The supported numerical range is:

```text
Minimum: 0
Maximum: 4294967295
```

Duration validation rules:

- Negative durations must be rejected.
- Durations exceeding the UInt32 range must be rejected.
- Null durations are permitted for events that do not require duration.
- Coding sessions should contain a positive duration under the proposed business policy.
- Non-integer duration values should be rejected during schema validation.

The UInt32 range represents the technical storage limit. Realistic business limits for coding sessions require team approval.

### 7.7 Duplicate Validation

The proposed logical event identity is:

```text
(source, event_id)
```

Duplicate records within a transformation batch are removed using Polars.

The current implementation retains the first occurrence.

Persistent duplicate protection across multiple processing batches remains pending because ClickHouse MergeTree does not enforce unique event identities.

### 7.8 Optional Field Validation

The project_id field may contain a null value when an activity cannot be associated with a specific project.

The metadata field may contain additional source-specific information.

Metadata extraction and validation are not yet implemented in the current transformation module.

### 7.9 Whitespace Standardization

Unnecessary leading and trailing whitespace must be removed from string fields before validation.

Example:

```text
Before: " DEV01 "
After:  "DEV01"
```

This prevents inconsistent identifiers and improves data quality.

## 8. Validation Examples

| Scenario | Expected Result | Reason |
|---|---|---|
| Valid GitHub commit | Accept | Required fields are valid |
| Missing user_id | Reject | Mandatory identifier missing |
| Empty event_id | Reject | Invalid event identity |
| Unsupported source | Reject | Source not recognized |
| Invalid timestamp | Reject | Timestamp cannot be parsed |
| Negative duration | Reject | Invalid duration |
| Duration exceeding UInt32 | Reject | Storage range exceeded |
| Null project_id | Accept | Optional field |
| Null duration for Slack message | Accept | Duration not required |
| Duplicate source and event_id | Deduplicate | Repeated event identity |
| Null duration for coding session | Reject under proposed policy | Required coding duration missing |
| GitHub event with message_sent | Reject under proposed mapping | Source and event type mismatch |
| Malformed JSON | Quarantine under proposed policy | Payload cannot be decoded |

## 9. Validation Processing Sequence

```text
Incoming Event
      |
      v
Preserve Raw Payload
      |
      v
JSON and Schema Validation
      |
      v
Extract Structured Fields
      |
      v
Whitespace Standardization
      |
      v
Required Field Validation
      |
      v
Source and Event-Type Validation
      |
      v
Timestamp and Duration Validation
      |
      v
Duplicate Detection
      |
      v
Validated Cleaned Event
```

This sequence represents the proposed target validation workflow. Some stages require further implementation.

## 10. Existing Automated Testing

The existing automated test module is:

```text
tests/test_event_transformer.py
```

The previous development session successfully validated twelve test cases covering:

- Valid event acceptance
- Duplicate removal
- Missing user ID
- Empty event ID
- Invalid source
- Invalid timestamp
- Negative duration
- Duration outside the supported range
- Nullable duration
- Valid coding duration
- Whitespace cleaning
- UTC timestamp conversion

| Metric | Result |
|---|---:|
| Total tests | 12 |
| Passed | 12 |
| Failed | 0 |
| Test success rate | 100% |

These results were recorded on 17 December 2026.

Additional tests are required for the newly proposed validation rules.

## 11. Data Quality Monitoring

The current transformation module reports:

| Metric | Description |
|---|---|
| original_records | Number of structured input records |
| valid_records | Number of records remaining after validation |
| invalid_records_removed | Number of records removed by validation |
| duplicate_records_removed | Number of duplicate records removed |
| total_records_removed | Total records excluded during cleaning |

The proposed monitoring strategy should additionally track:

- Malformed JSON records
- Rejection counts by validation rule
- Rejection counts by source
- Cross-batch duplicate records
- Successfully loaded cleaned records

## 12. Current Limitations

- Validation has been performed using synthetic developer activity data.
- Malformed JSON can currently interrupt batch decoding.
- Source-specific event-type rules are not yet enforced.
- Positive duration requirements for coding sessions are not yet enforced.
- Metadata extraction and validation remain pending.
- Rejection reasons are not yet stored individually.
- Automated cleaned-table loading remains pending.
- Cross-batch duplicate protection remains pending.
- The final incoming event contract requires team approval.

## 13. Conclusion

The defined incoming event schema and validation rules establish a consistent foundation for processing developer activity events in CogniStream.

The existing Polars transformation module implements core cleaning and validation functionality. Additional proposed rules will strengthen data quality, traceability and reliability during future pipeline integration.