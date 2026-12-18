# CogniStream — Airflow Ingestion Integration

## 1. Purpose

This document describes how the CogniStream Python ingestion pipeline can be called from Apache Airflow.

The ingestion module exposes a reusable Python function that generates, extracts, validates, and saves unified developer activity events.

The function is designed to be called directly by an Airflow task without requiring a separate terminal command.

## 2. Supported Activity Sources

The current ingestion runner supports four mock activity sources:

| Source | Description |
|---|---|
| GitHub | Mock commits, issues, and pull-request activity |
| Slack | Mock messages and communication activity |
| Jira | Mock task, status, assignment, and worklog activity |
| VS Code | Mock coding and IDE activity |

**Note:** The current unified runner uses mock generators. It does not make live API requests to these services.

## 3. Python Entry Point

Module:

`ingestion.runner`

Callable function:

`run_ingestion()`

Import:

```python
from ingestion.runner import run_ingestion
```

## 4. Function Parameters

| Parameter | Default | Description |
|---|---|---|
| count_per_source | 25 | Number of events generated per source |
| seed | 42 | Random seed for reproducible mock data |
| project_id | COGNI-CORE | Project identifier assigned to events |
| per_page | 10 | Number of events extracted per page |
| output_path | data/generated/unified_events.json | Destination for the unified JSON file |
| end_time | None | Optional timezone-aware reference time for event generation |
| generated_at | None | Optional timezone-aware payload generation timestamp |

Both timestamp parameters must be timezone-aware when supplied.

## 5. Example Python Invocation

```python
from ingestion.runner import run_ingestion

summary = run_ingestion(
    count_per_source=25,
    seed=42,
    project_id="COGNI-CORE",
    per_page=10,
    output_path="data/generated/unified_events.json",
)

print(summary)
```

## 6. Execution Workflow

The ingestion function performs the following operations:

1. Generates mock activity events from all four sources.
2. Creates a shared mock source client for each source.
3. Extracts events through the common paginated extraction interface.
4. Normalizes the events into the common ActivityEvent schema.
5. Combines and chronologically sorts the extracted events.
6. Checks for duplicate event IDs.
7. Builds the unified event payload.
8. Validates the complete payload.
9. Creates the output directory when necessary.
10. Saves the validated events as a JSON file.
11. Returns a compact execution summary.

## 7. Output Event Schema

Every normalized event follows the seven-field schema:

| Field | Description |
|---|---|
| event_id | Unique event identifier |
| user_id | Developer identifier |
| source | Originating activity source |
| event_type | Type of developer activity |
| timestamp | Time of event in UTC |
| project_id | Associated project identifier |
| metadata | Source-specific event information |

## 8. Execution Summary

After successful execution, `run_ingestion()` returns a dictionary similar to:

```json
{
    "status": "success",
    "output_path": "absolute/path/to/unified_events.json",
    "total_count": 100,
    "source_counts": {
        "github": 25,
        "slack": 25,
        "jira": 25,
        "vscode": 25
    },
    "generated_at": "2026-12-18T12:00:00Z"
}
```

The summary contains basic execution metadata instead of the complete event dataset.

This keeps the return value suitable for Airflow task communication and avoids passing large event collections through XCom.

## 9. Airflow Integration Example

The following is an example of a Python callable that an Airflow DAG can invoke:

```python
from ingestion.runner import run_ingestion


def cognistream_ingestion_task():
    return run_ingestion(
        count_per_source=25,
        seed=42,
        project_id="COGNI-CORE",
        per_page=10,
        output_path="/shared/cognistream/unified_events.json",
    )
```

The output path is illustrative. The Airflow environment must provide a writable directory accessible to the ingestion task.

If downstream tasks run in different workers or containers, the output directory must be shared or replaced with an appropriate shared-storage destination.

The Airflow DAG definition, task scheduling, retries, and downstream database loading are managed by the pipeline integration team.

## 10. Command-Line Execution

The same pipeline can also be executed independently from the project root:

```powershell
python -m ingestion.runner --count-per-source 25 --per-page 10 --seed 42 --output data/generated/unified_events.json
```

The command-line interface and reusable Python interface use the same ingestion implementation.

## 11. Validation and Testing Evidence

The ingestion implementation currently includes:

- Common event schema validation.
- Source and event-type consistency checks.
- Timestamp and metadata validation.
- Duplicate event ID detection.
- Pagination metadata validation.
- Extraction count verification.
- Unified payload validation.
- Structured logging.

**Latest test evidence:**

- 102 existing unit tests passed.
- 3 dedicated Airflow-callable runner tests passed.
- Full regression suite: 105 tests passed.

A complete mock ingestion run also successfully generated and saved 100 unified events, with 25 events from each source and 12 paginated requests.

## 12. Integration Notes and Limitations

- The current runner uses mock data generators rather than live external APIs.
- The `run_ingestion()` function is reusable by Airflow but does not itself create or schedule an Airflow DAG.
- Airflow must have access to the CogniStream Python package and its installed dependencies.
- The output directory must be writable and accessible to downstream tasks.
- Downstream ClickHouse integration is handled separately.
- Event activity metrics should be interpreted as workflow indicators, not direct measurements of a developer's mental state.

## 13. Ownership

**Python & API Ingestion:** Aditya Singh Bisht

**Pipeline Integration and Airflow:** Lav Kumar

**Database and Analytics:** Manash Mandal

**Frontend and BI Dashboard:** Ankush Pal
