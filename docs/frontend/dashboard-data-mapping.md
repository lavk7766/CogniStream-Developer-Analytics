# CogniStream Dashboard to API Field Mapping

**Prepared by:** Ankush Pal (Frontend & BI Dashboard Developer)
**Date:** 24 December 2026
**Status:** Draft for review by Lav Kumar
**Based on:** `backend/app/routes/analytics.py` and `docs/api_integration_contract.md` (20 Dec 2026, draft)

This document replaces the earlier draft. It uses the fields the FastAPI backend actually returns. The analytics tests in the backend use mocked ClickHouse responses, so the dashboard has been tested against a fake API with the same response shapes, not against live data.

## 1. Endpoints used by the dashboard

| Endpoint | Used by | Status |
|---|---|---|
| `GET /api/v1/analytics/overview` | Overview KPI cards, "Last updated" | Integrated |
| `GET /api/v1/analytics/activity` | Activity charts, source table, donut | Integrated |
| `GET /api/v1/analytics/sessions` | Activity timeline (uninterrupted blocks) | Pending in backend |
| `GET /api/v1/analytics/context-switches` | Context Switching page and KPI | Pending in backend |
| `GET /health`, `GET /health/database` | Service functions exist; not shown in the UI | Available |

## 2. Filter to query parameter mapping

| Dashboard filter | API parameter | Value sent |
|---|---|---|
| Start date | `start_date` | `YYYY-MM-DD` |
| End date | `end_date` | `YYYY-MM-DD` (inclusive) |
| Source | `source` | `github`, `slack` or `vscode` (display names GitHub, Slack, VS Code are converted) |
| Developer | `user_id` | e.g. `DEV01` |
| Project | `project_id` | e.g. `PRJ001` |

"All" selections send no parameter. The dashboard checks that the start date is not after the end date before calling the API. The backend also returns `400` with a `detail` message for this and for unsupported sources.

## 3. Overview response mapping

| API field | Dashboard element | Handling |
|---|---|---|
| `total_events` | Total Events KPI | Missing or null is shown as 0 with an "incomplete response" notice |
| `active_developers` | Active Developers KPI | Same as above |
| `last_updated` | "Last updated" in the page header | ISO string, shown as UTC. `null` (no events) is shown as "not available" |

## 4. Activity response mapping

| API field | Dashboard element | Handling |
|---|---|---|
| `daily[].date` | X axis of the trend and stacked charts | `YYYY-MM-DD`, shown as "15 Dec". Days with no row are filled with 0 |
| `daily[].github`, `.slack`, `.vscode` | One series per source | A source key is absent when it has no events that day, so a missing key is 0 |
| `source_totals[].source` / `.events` | Donut chart, Events and Share columns of the source table | If `source_totals` is missing, totals are summed from `daily` |
| (derived) average per day | Source table | `events / number of days in the selected range` |
| (derived) peak day | Source table | Day with the most events for that source |

## 5. Dashboard states and how they were tested

The fake API (`frontend/dev-tools/fake-api.mjs`) returns the real response shapes and can simulate failures.

| State | Behavior | Test |
|---|---|---|
| Loading | Grey skeleton blocks and "Loading data..." | Implemented. Not visually confirmed (too fast to capture in screenshots) |
| Empty | "No live activity for the selected filters." | Tested (`empty` mode) |
| Server error (500) | Red banner with the backend's `detail` text, Try again button, mock data shown | Tested (`error` mode) |
| Server unreachable | Red banner, Try again button, mock data shown | Tested (no backend running) |
| Timeout (8 seconds) | Red banner "The API took too long to respond" | Tested (`slow` mode) |
| Incomplete response | Amber notice listing the missing fields, missing values shown as 0 | Tested (`partial` mode) |
| Null or malformed response | Same notice with all fields listed, no crash | Tested (`null` mode) |

Run the fake API with `node dev-tools/fake-api.mjs [ok|slow|empty|error|partial|null]`. Setting `VITE_DATA_SOURCE=mock` in `.env.local` skips the API and shows mock data only. `VITE_API_BASE_URL` sets the backend address (default `http://localhost:8000`).

## 6. Remaining mock-data dependencies

| Dashboard element | Why it is mock | Needed from the backend |
|---|---|---|
| Context Switches KPI, chart and page | No endpoint yet, and the definition is not agreed | `/context-switches` and a confirmed definition |
| Activity timeline (uninterrupted blocks) | Not built; needs session data | `/sessions` |
| Source Views page: events by type, activity by hour, events by developer, source comparison by developer, average duration | The API returns no breakdowns by event type, hour or developer, and no duration | Breakdown endpoint or `group_by` option, and `duration_seconds` |
| Developer and project dropdown options | Hard-coded lists (`DEV01` to `DEV04`, `PRJ001`, `PRJ002`) | An endpoint listing available developers and projects |
| KPI change badges (for example +12%) | Removed. The API returns no previous-period values | Optional: comparison values |

## 7. Questions and requests for Lav

1. **Backend access:** how will the React app reach the FastAPI backend from a different network (Tailscale, deployed URL, or local run)? CORS currently allows only `http://localhost:5173`, which suits local development.
2. **Context switches:** confirm the definition. The dashboard's working definition is a change of source between two consecutive events by the same developer on the same day.
3. **`last_updated`:** the backend returns `max(ingested_at)`, which is ingestion time and not event time. Please confirm this is intended, and whether it includes a timezone suffix.
4. **Event types:** the contract shows dotted names such as `github.commit.created`. The dashboard's mock data uses simple names. Which names will the API return?
5. **Breakdowns and filter options:** are endpoints for event-type, hourly and per-developer breakdowns, and for filter options, planned?
6. **Duration:** will `duration_seconds` be added to the ingestion model and the API?
7. **Refresh interval:** how often should the dashboard reload data?

## 8. Interpretation caveat

Context switches and uninterrupted blocks are activity-based proxies. The dashboard states on every page that they do not measure mental state or cognitive load.
