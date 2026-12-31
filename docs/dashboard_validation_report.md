# CogniStream Dashboard Validation Report

**Validation date:** 31 December 2026
**Validated by:** Ankush Pal
**Role:** Frontend & BI Dashboard Developer
**Branch:** `ankush-pal`

## 1. Validation Scope

The dashboard was manually checked against FastAPI analytics responses and the agreed source and context-switching definitions.

This validation includes the recovery of remote ClickHouse connectivity, backend API verification and visual testing of all four frontend dashboard pages.

## 2. Backend Validation

| Check | Result |
|---|---|
| Python compilation | Passed |
| Backend test suite | Passed — 11 tests |
| API health endpoint | Passed |
| Remote ClickHouse HTTP ping | Passed — HTTP 200 |
| ClickHouse database health | Passed — HTTP 200 |
| Analytics overview endpoint | Passed — HTTP 200 |
| Analytics activity endpoint | Passed — HTTP 200 |
| Context-switching endpoint | Passed — HTTP 200 |
| CORS headers on server-error responses | Verified after middleware update |

### 2.1 Connectivity Recovery — 31 December 2026

- Remote ClickHouse endpoint `http://100.105.31.122:8123/ping` returned HTTP 200 from the developer laptop.
- FastAPI `/health/database` returned `{"status":"healthy","database":"ClickHouse"}`.
- The earlier connection-reset issue was no longer reproducible during the follow-up test.
- All three analytics endpoints successfully queried ClickHouse.

### 2.2 Analytics API Results

| Metric | Result |
|---|---:|
| Overview total events (all available dates) | 79 |
| Active developers | 7 |
| Selected date-range events (15–21 Dec) | 52 |
| GitHub events | 19 |
| Slack events | 15 |
| VS Code events | 17 |
| Jira events | 1 |
| Context switches | 18 |

The selected date-range total of 52 includes 19 GitHub, 15 Slack, 17 VS Code and 1 Jira event.

## 3. Frontend Manual Validation

| Area | Validation | Result |
|---|---|---|
| Overview | Live API connection and KPI cards | Passed |
| Overview | Total Events: 52 for selected date range | Passed |
| Overview | Active Developers: 7 | Passed |
| Overview | Context Switches: 18 | Passed |
| Overview | Activity and context-switching charts | Passed |
| Activity | Daily GitHub, Slack and VS Code values match API | Passed |
| Activity | Source totals, shares and comparison table | Passed |
| Source Views | GitHub tab: 19 events, average 2.7/day | Passed |
| Source Views | Slack tab: 15 events, average 2.1/day | Passed |
| Source Views | VS Code tab: 17 events, average 2.4/day | Passed |
| Source Views | Each tab displays only its selected source chart | Passed |
| Source Views | Jira excluded from active source views | Passed |
| Context Switching | Total switches: 18 | Passed |
| Context Switching | Daily trend: 4, 4, 1, 5, 4, 0, 0 | Passed |
| Filters | Date range filter | Passed |
| Filters | Developer filter | Passed |
| Filters | Project filter | Passed |
| Filters | Source filter hidden on Context Switching | Passed |
| API status | Live API indicator visible on all validated pages | Passed |
| Error handling | Dashboard no longer displays the previous API fallback error | Passed |

## 4. Context-Switching Definition

Context switches count transitions between consecutive events from different normalized sources for the same developer on the same date.

- Included sources: GitHub, Slack and VS Code.
- Jira events are excluded before calculating transitions.
- Events are ordered by `event_timestamp` and `event_id`.
- The source filter is not applied to context-switching calculations because transitions require cross-source events.

## 5. Data Freshness and Limitations

- The latest data returned by the API during the December 31 validation was timestamped **21 December 2026, 16:29:38 UTC**.
- The API and remote ClickHouse connectivity recovered successfully, but fresh ingestion after December 21 has not yet been confirmed.
- The available dataset returned 79 events overall, with 52 events in the selected December 15–21 date range.
- Manash reported a `MEMORY_LIMIT_EXCEEDED` error in ClickHouse background merge logs, with a memory limit of 3.39 GiB. This remains a monitoring item; its impact on ingestion has not been established.
- The Activity API does not currently provide event-type, hourly or developer-level breakdowns. These are therefore not represented as live analytics.
- Jira may appear in raw activity source totals, but it is excluded from the three active source views and context-switching calculations.
- Successful API and database checks do not independently establish that continuous or scheduled ingestion is operating end to end.

## 6. Overall Result

**Backend validation: Passed**

**Frontend manual validation: Passed**

**Remote ClickHouse connectivity: Recovered and verified**

All tested backend endpoints and all four dashboard pages passed validation on December 31, 2026. Fresh ingestion after December 21 and the ClickHouse background merge memory warning remain outstanding operational items.
