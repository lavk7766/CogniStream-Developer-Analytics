# CogniStream Dashboard Data Mapping

**Prepared by:** Ankush Pal (Frontend & BI Dashboard Developer)
**Status:** Draft for review by Lav Kumar
**Based on:** `docs/api_integration_contract.md` (17 Dec 2026)

## 1. Purpose

Maps the common event schema to dashboard filters and visualizations, and lists the API response shapes the React dashboard needs. Items marked **PROPOSED** are not yet in the contract and need Lav's approval.

## 2. Schema field to dashboard mapping

| Schema field | Used for | Where in the dashboard |
|---|---|---|
| `event_id` | Counting events (total events KPI) | Overview KPI card |
| `user_id` | Distinct developers; user filter | Active Developers KPI, filter bar |
| `project_id` | Project filter (nullable) | Filter bar |
| `source` | Source breakdown and source filter | Stacked bar, donut chart, filter bar |
| `event_type` | Activity type breakdown | Activity page tooltip and table |
| `event_timestamp` | Time axis, date range filter, timeline | Trend charts, activity timeline |
| `duration_seconds` | Session length (nullable) | Sessions view, uninterrupted blocks |
| `metadata` | Display text only | Tooltip or detail row |

## 3. Filters

Common query parameters for all analytics endpoints (**PROPOSED**):

| Parameter | Example | Notes |
|---|---|---|
| `start_date` | `2026-12-15` | UTC, ISO 8601 date |
| `end_date` | `2026-12-21` | UTC, inclusive |
| `source` | `github` | Optional; value casing needs confirmation |
| `user_id` | `DEV01` | Optional |
| `project_id` | `PRJ001` | Optional |

## 4. Response shapes the dashboard needs

### 4.1 `GET /api/v1/analytics/overview` (already in the contract)

```json
{
  "total_events": 1250,
  "active_developers": 8,
  "context_switches": 145,
  "last_updated": "2026-12-16T18:00:00Z"
}
```

### 4.2 `GET /api/v1/analytics/activity` (**PROPOSED**)

```json
{
  "daily": [
    { "date": "2026-12-15", "github": 120, "slack": 210, "jira": 64, "vscode": 340 }
  ],
  "source_totals": [
    { "source": "vscode", "events": 1960 }
  ]
}
```

### 4.3 `GET /api/v1/analytics/sessions` (**PROPOSED**)

```json
{
  "blocks": [
    { "user_id": "DEV01", "start": "2026-12-15T09:00:00Z", "end": "2026-12-15T10:20:00Z", "duration_seconds": 4800, "source": "vscode" }
  ],
  "average_block_seconds": 2700
}
```

### 4.4 `GET /api/v1/analytics/context-switches` (**PROPOSED**)

```json
{
  "daily": [
    { "date": "2026-12-15", "switches": 210 }
  ],
  "total": 1145
}
```

### 4.5 Errors

Use the standard error response from the contract. The dashboard shows an error card with a retry button.

## 5. Dashboard states

| State | Behavior |
|---|---|
| Loading | Skeleton or spinner inside each card |
| Empty | "No activity for the selected range" message |
| Error | Error card with a retry button |
| Stale | Show `last_updated` and flag data older than the refresh interval |

## 6. Interpretation caveat

Context switches and uninterrupted blocks are activity-based proxies. The dashboard must not claim to measure a person's mental state or cognitive load. Chart and KPI descriptions should say so.

## 7. Open questions for Lav

1. Should `source` values be lowercase (`github`) or display names (`GitHub`)? The contract uses both.
2. How is a context switch defined (a change of `source`, a gap threshold, or both)?
3. Do `/activity`, `/sessions` and `/context-switches` shapes above work, or should the backend define them?
4. Should overview support delta values (change vs previous period) for the KPI badges?
5. What refresh interval should the dashboard assume?
