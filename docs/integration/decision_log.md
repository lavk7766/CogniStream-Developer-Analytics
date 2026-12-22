# CogniStream — Integration Decision Log

**Prepared by:** Lav Kumar
**Date:** 22 December 2026
**Status:** Proposed — Pending Team Approval

## 1. Purpose

This document records integration findings, proposed decisions, unresolved questions and responsible team members. Verified implementation details are distinguished from decisions that still require approval.

## 2. Verified Findings

| ID | Finding | Evidence | Status |
|---|---|---|---|
| V01 | The common ActivityEvent schema supports github, slack, jira and vscode. | Aditya commit 24edbdf: ingestion/common/schema.py | Verified |
| V02 | ActivityEvent requires event_id, user_id, source, event_type, timestamp and project_id. Metadata defaults to an empty dictionary. | Aditya commit 24edbdf: ingestion/common/schema.py | Verified |
| V03 | Event timestamps must be timezone-aware and are normalized to UTC. | Aditya commit 24edbdf: ingestion/common/schema.py | Verified |
| V04 | duration_seconds is not part of the current ActivityEvent model. | Aditya commit 24edbdf: ingestion/common/schema.py | Verified |
| V05 | The runner invokes mock generators for all four sources. | Aditya commit 24edbdf: ingestion/runner.py | Verified |
| V06 | The runner validates the unified payload before writing the JSON output. | Aditya commit 24edbdf: ingestion/runner.py | Verified |
| V07 | Validation checks required fields, source values, event type prefixes, timestamps, metadata, duplicate IDs, total count and source counts. | Aditya commit 24edbdf: ingestion/common/validation.py | Verified |
| V08 | The runner is callable through run_ingestion() and returns an execution summary. | Aditya commit 24edbdf: ingestion/runner.py | Verified |
| V09 | Ankush prepared three dashboard wireframes and a proposed API data mapping. | Ankush commit 03a0b9d | Verified |
| V10 | Ankush's proposed analytics response structures are awaiting integration review. | Ankush commit 03a0b9d: docs/frontend/dashboard-data-mapping.md | Pending review |

## 3. Proposed Integration Decisions

| ID | Topic | Proposed Direction | Owner | Status |
|---|---|---|---|---|
| D01 | Source naming | Use lowercase canonical source identifiers. | Lav and Aditya | Pending approval |
| D02 | Jira | Keep Jira in the mock ingestion source list; confirm final product scope. | Team | Pending approval |
| D03 | project_id | Retain as required in the current ActivityEvent model. | Aditya and Lav | Pending approval |
| D04 | duration_seconds | Keep outside ActivityEvent until the team agrees on its source and calculation. | Aditya and Manash | Pending approval |
| D05 | Event IDs | Retain runner-level duplicate rejection; agree on cross-run and database deduplication policy. | Aditya and Manash | Pending approval |
| D06 | Timestamp mapping | Map ingestion timestamp to ClickHouse event_timestamp in UTC. | Manash and Lav | Pending integration test |
| D07 | Dashboard API shapes | Review Ankush's proposed response structures before implementation. | Lav and Ankush | Pending approval |
| D08 | Context switches | Define an activity-based calculation using an agreed source-change and/or time-gap rule. | Lav, Manash and Ankush | Pending approval |
| D09 | KPI comparisons | Defer delta values until comparison-period logic is agreed. | Lav and Ankush | Pending approval |
| D10 | Refresh interval | Decide after API and dashboard integration testing. | Lav and Ankush | Pending approval |

## 4. Integration Dependencies

1. Confirm the final source scope and event schema.
2. Confirm the ClickHouse raw and processed data handoff.
3. Verify remote ClickHouse connectivity and automated insertion.
4. Define and implement Airflow DAG tasks, dependencies, retries and scheduling.
5. Approve analytics API response structures and query parameters.
6. Complete FastAPI-to-ClickHouse integration.
7. Complete React-to-FastAPI integration.
8. Reconcile event counts across pipeline stages.

## 5. Ownership

- **Lav Kumar:** Integration contract, decision coordination, Airflow orchestration and FastAPI integration.
- **Aditya Singh Bisht:** Source ingestion, common event schema, mock generators and payload validation.
- **Manash Mandal:** ClickHouse schema, data transformation, validation and database integration.
- **Ankush Pal:** Dashboard wireframes, API data mapping, React components and dashboard integration.

## 6. Review Record

This decision log was prepared on 22 December 2026 using source code and documentation from the team's existing commits. It is a retrospective integration review and does not claim that these decisions were approved or completed on 18 December 2026.

**Prepared by:** Lav Kumar
**Role:** Team Lead & Data Pipeline Integration Engineer

## 7. Dashboard API Mapping Review

**Source:** Ankush Pal, `docs/frontend/dashboard-data-mapping.md`, commit `03a0b9d`.

| Topic | Review Finding | Proposed Direction | Status |
|---|---|---|---|
| Source naming | Dashboard mapping asks whether source values should be lowercase or display names. | Use lowercase values in API filters and data; frontend may display friendly labels such as GitHub. | Proposed |
| Activity response | Daily source counts and source totals are proposed. | Retain as a draft pending backend query validation. | Pending |
| Sessions response | Proposed response contains blocks and duration values. Current ActivityEvent does not provide duration_seconds. | Defer approval until session calculation and duration source are defined. | Pending |
| Context-switch response | Daily and total switch counts are proposed. | Define calculation and validate against processed event data before approval. | Pending |
| KPI deltas | Previous-period comparison values are optional dashboard enhancements. | Defer from the first API version. | Proposed |
| Refresh interval | No measured API performance target is available. | Decide after live integration testing. | Pending |

### Context-Switch Definition — Proposed

A context switch may be counted when two consecutive qualifying activity events belong to different sources, provided the gap between them is within a team-approved threshold.

The inactivity-gap threshold, event ordering, treatment of simultaneous events and treatment of missing timestamps must be agreed before implementation.

Context-switch counts and uninterrupted activity blocks are activity-based proxies. They must not be presented as direct measurements of mental state or cognitive load.

### Dashboard States

The dashboard mapping specifies:

- Loading: skeleton or spinner.
- Empty: no activity message for the selected range.
- Error: error card with retry action.
- Stale: display last_updated and flag data older than the agreed refresh interval.

These are frontend requirements and should be verified during React-to-FastAPI integration testing.

## 8. Follow-up Review Date

The dashboard mapping was reviewed retrospectively on 22 December 2026. Proposed API structures and decisions remain subject to team review. This review does not imply that the API endpoints have been implemented or approved.
