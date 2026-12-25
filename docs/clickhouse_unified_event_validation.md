# ClickHouse Unified Event Loading and Schema Validation

**Contributor:** Manash Mandal
**Project:** CogniStream Developer Analytics
**Date:** 25 December 2026
**Role:** Data Engineer & Analytics Developer

## 1. Objective

Validate the unified developer activity dataset and verify its compatibility with the ClickHouse raw and processed tables.

The validation covers GitHub, Slack, and VS Code event sources.

## 2. Unified Dataset Validation

**Input file:** `data/generated/unified_events.json`

**Validation command:**
```bash
python -m ingestion.common.validation data/generated/unified_events.json
```

**Result:** Validation passed.

| Source | Events |
|---|---:|
| GitHub | 25 |
| Slack | 25 |
| VS Code | 25 |
| **Total** | **75** |

All 75 events passed the validation checks for required fields, source, event type, timestamps, metadata, and duplicate event IDs.

## 3. ClickHouse Batch Export

**Export command:**
```bash
python -m ingestion.export_clickhouse_batch
```

Generated files:
- `data/generated/clickhouse_raw_records.json`
- `data/generated/clickhouse_processed_records.json`

| Output | Records |
|---|---:|
| Raw records | 75 |
| Processed records | 75 |

The adapter maps common event fields into the processed table and stores the complete serialized event in the raw table.

## 4. Insertion Dry Run

**Command:**
```bash
python -m ingestion.insert_clickhouse_batch
```

Dry-run results:

| Metric | Result |
|---|---:|
| Generated raw records | 75 |
| Generated processed records | 75 |
| New raw records | 0 |
| New processed records | 0 |

All 75 event IDs were already present in ClickHouse. Therefore, no additional insertion was necessary.

## 5. ClickHouse Database Verification

Read-only queries were executed against:
- `cognistream.raw_events`
- `cognistream.processed_events`

Actual database totals:

| Table | Total records |
|---|---:|
| raw_events | 79 |
| processed_events | 79 |

Source distribution:

| Source | Raw records | Processed records |
|---|---:|---:|
| github | 25 | 25 |
| slack | 25 | 25 |
| vscode | 25 | 25 |
| GitHub (historical) | 1 | 1 |
| Slack (historical) | 1 | 1 |
| Jira (historical) | 1 | 1 |
| VSCode (historical) | 1 | 1 |
| **Total** | **79** | **79** |

The four additional records are historical sample records dated 16 December 2026. They were retained without modification.

## 6. Data Integrity Results

| Validation | Result |
|---|---:|
| Invalid JSON records | 0 |
| Duplicate raw event IDs | 0 |
| Duplicate processed event IDs | 0 |
| Invalid raw timestamps | 0 |
| Current raw events | 75 |
| Unique current raw event IDs | 75 |
| Matching processed events | 75 |
| Raw events without processed records | 0 |
| Processed events without raw records | 0 |

**Raw-to-processed consistency result:**
```text
(75, 75, 75, 0, 0)
```

This confirms that all 75 current unified events have corresponding records in both ClickHouse tables.

## 7. Technical Implementation

Technologies and tools used:
- Python
- ClickHouse
- clickhouse-connect
- JSON serialization
- Event validation
- SQL verification queries

## 8. Conclusion

The latest unified dataset containing 75 developer activity events was successfully validated and exported into ClickHouse-compatible raw and processed batches.

Database connectivity, source distribution, JSON validity, timestamp validity, duplicate checks, and raw-to-processed event ID consistency were verified successfully.

No additional database insertion was necessary because all 75 current events were already present.

**Contribution:** Unified event export, ClickHouse database verification, and raw-to-processed schema consistency validation.
