# CogniStream Dashboard Validation Report

**Validation date:** 29 December 2026  
**Validated by:** Ankush Pal  
**Role:** Frontend & BI Dashboard Developer  
**Branch:** `ankush-pal`

## 1. Validation Scope

The dashboard was manually checked against the FastAPI analytics responses and the agreed source and context-switching definitions.

## 2. Backend Validation

| Check | Result |
|---|---|
| Python compilation | Passed |
| Backend test suite | Passed — 11 tests |
| API health endpoint | Passed |
| ClickHouse database health | Passed |
| Analytics overview endpoint | Passed |
| Analytics activity endpoint | Passed |
| Context-switching endpoint | Passed |

## 3. Frontend Manual Validation

| Area | Validation | Result |
|---|---|---|
| Overview | Total Events: 52 | Passed |
| Overview | Active Developers: 7 | Passed |
| Overview | Context Switches: 18 | Passed |
| Activity | Daily GitHub, Slack and VS Code values match API | Passed |
| Source Views | GitHub, Slack and VS Code tabs checked | Passed |
| Source Views | Jira excluded from active source views | Passed |
| Context Switching | Daily trend: 4, 4, 1, 5, 4, 0, 0 | Passed |
| Filters | Date range filter | Passed |
| Filters | Developer filter | Passed |
| Filters | Project filter | Passed |
| Filters | Source filter hidden on Context Switching | Passed |

## 4. Context-Switching Definition

Context switches count transitions between consecutive events from different normalized sources for the same developer on the same date.

- Included sources: GitHub, Slack and VS Code.
- Jira events are excluded before calculating transitions.
- Events are ordered by `event_timestamp` and `event_id`.
- The source filter is not applied to context-switching calculations because transitions require cross-source events.

## 5. Data Freshness and Limitations

- The latest data returned by the API during validation was timestamped **21 December 2026**.
- The dashboard successfully retrieves data from the connected API and ClickHouse database, but the available dataset is not current through the validation date.
- The Activity API does not currently provide event-type, hourly or developer-level breakdowns. These are therefore not represented as live analytics.
- Jira may appear in raw activity source totals, but it is excluded from the three active source views and context-switching calculations.
- Successful API and database checks do not independently establish that continuous or scheduled ingestion is operating end to end.

## 6. Overall Result

**Backend validation: Passed**  
**Frontend manual validation: Passed**

All listed dashboard checks passed. Data freshness and the limitations above remain documented for review.
