# CogniStream: Dashboard Layouts and Metric Definitions

Status: design specification (layouts, KPI cards, charts, filters, definitions).
Stack: React + Tremor.js, data served by FastAPI from ClickHouse.

## 0. Data constraints (read first)

The common event model has **no `duration_seconds`**. Events are point-in-time records, so the dashboard cannot know how long any activity actually lasted.

Two rules follow from this:

1. **Actual duration is not available.** Anything labelled "duration" or "working time" must not be shown.
2. **Elapsed session span is an estimate.** It is the time between a session's first and last event. It includes idle time and is only an upper bound on activity. It is always labelled **"Elapsed span (estimated)"**, shown in a muted style, with an info tooltip, and never summed into "hours worked".

### Assumed event fields
`event_id, developer_id, team, source (github | slack | jira | ide), event_type, project, event_ts`
(Adjust names to match the common event model.)

## 1. Global filters (top bar, apply to every page)

| Filter | Type | Notes |
|---|---|---|
| Date range | date range picker | default: last 14 days |
| Developer | multi-select | |
| Team | multi-select | |
| Source | multi-select | github / slack / jira / ide |
| Project | multi-select | |
| Session timeout (min) | number input | default 30; must match the sessionization logic in the Polars code |
| Long-gap threshold (min) | number input | default 60; used only on the Interruption page |

## 2. Page layouts

### Page A: Developer Activity Sessions

```
[ Total sessions ] [ Avg events / session ] [ Median elapsed span (est.) ] [ Active developers ]
+-------------------------------------+------------------------------------+
| Sessions per day (bar chart)        | Session start-time distribution    |
|                                     | (bar, by hour of day)              |
+-------------------------------------+------------------------------------+
| Session table                                                            |
| developer | session # | start | end | elapsed span (est.) | event count  |
+--------------------------------------------------------------------------+
```

- **KPI cards:** session count, average events per session, median elapsed span (est.), active developers.
- **Charts:** sessions per day (bar), start-hour histogram (bar).
- **Table columns:** session count, start time, end time, elapsed span (est.), event count. The span column header has an info icon pointing to the definition.

### Page B: Activity Metrics

```
[ Total events ] [ Events / developer / day ] [ Active days ] [ Top source ]
+-------------------------------------+------------------------------------+
| Events over time (area, stacked     | Events by source (donut)           |
| by source)                          |                                    |
+-------------------------------------+------------------------------------+
| Events by event_type (bar list)     | Events by project (bar list)       |
+-------------------------------------+------------------------------------+
| Developer x hour-of-day event counts (heatmap-style grid)                |
+--------------------------------------------------------------------------+
```

Only count-based statistics appear here: totals, per-day averages, medians, distributions.

### Page C: Activity Duration (Actual vs Estimated)

```
+--------------------------------------------------------------------------+
| Callout (warning): "Actual duration is unavailable (no duration_seconds  |
| in the event model). Values below are ESTIMATED elapsed spans."          |
+---------------------------+----------------------------------------------+
| Actual duration           | Elapsed session span (estimated)             |
| Not available (greyed)    | KPI: median / p90 span                       |
+---------------------------+----------------------------------------------+
| Elapsed span distribution (histogram, labelled "estimated")              |
| Elapsed span by developer (bar, labelled "estimated")                    |
+--------------------------------------------------------------------------+
```

- The "Actual duration" card is deliberately shown empty with the label "Not available in current data", so the gap is visible rather than hidden.
- Every chart on this page carries an "(estimated)" suffix in its title and axis labels, and uses a distinct color from the rest of the dashboard.
- There is no "hours worked" total anywhere.

### Page D: Interruption Proxies

```
[ Long gaps (count) ] [ Gaps / developer / day ] [ Median gap length ] [ Longest gap ]
+-------------------------------------+------------------------------------+
| Long gaps per day (bar)             | Gap-length distribution (histogram)|
+-------------------------------------+------------------------------------+
| Long gaps by hour of day (bar)      | Long gaps by developer (bar list)  |
+-------------------------------------+------------------------------------+
| Gap table: developer | gap start | gap end | gap length | event before /  |
| event after                                                              |
+--------------------------------------------------------------------------+
```

These are **proxies**. A long gap means no recorded events; it does not prove an interruption (the developer may have been in a meeting, at lunch or away). The page header states this.

### Page E: Task-Switch Proxies

```
[ Project switches ] [ Source switches ] [ Switches / 100 events ] [ Avg switches / session ]
+-------------------------------------+------------------------------------+
| Switches per day (stacked bar:      | Switches by developer (bar list)   |
| project vs source)                  |                                    |
+-------------------------------------+------------------------------------+
| Transition matrix: from-source -> to-source (heatmap-style grid)         |
+--------------------------------------------------------------------------+
| Top project transitions (table): from project | to project | count      |
+--------------------------------------------------------------------------+
```

## 3. Metric definitions

Shown in an info tooltip on each KPI card and chart, and collected on a "Definitions" page.

| Metric | Definition | Caveat |
|---|---|---|
| Event | One record in the common event model. | Point-in-time, no length. |
| Session | A run of one developer's events where no two consecutive events are more than the *session timeout* apart. | Depends on the timeout chosen. |
| Session start / end | Timestamp of the first / last event in the session. | |
| Event count (session) | Number of events in the session. | |
| **Elapsed session span (estimated)** | `session end - session start`. | **Not working time.** Includes idle time. A single-event session has span 0. |
| Actual duration | Time actually spent on an activity. | **Unavailable** (`duration_seconds` missing). |
| Inactivity gap | Time between two consecutive events by the same developer on the same day. | |
| Long inactivity gap | An inactivity gap >= the *long-gap threshold*. | Interruption **proxy** only; cause unknown. |
| Project switch | Consecutive events by the same developer with different `project` values. | Proxy for task switching. |
| Source switch | Consecutive events by the same developer from different `source` values. | Can be normal workflow (e.g. IDE -> GitHub). |
| Switches / 100 events | `(switches / events) * 100`. | Normalises for activity volume. |

## 4. API endpoints needed (for the FastAPI layer)

- `GET /api/sessions` (list and aggregates)
- `GET /api/activity/summary`
- `GET /api/duration/estimated`
- `GET /api/interruptions/gaps`
- `GET /api/switches`

All accept the global filters as query params.

## 5. Implementation notes

- Build each page as a React component under `dashboard/src/pages/`; shared `KpiCard`, `FilterBar`, `MetricInfo` (tooltip) components.
- Use mock data first, then wire to the API.
- Keep the "(estimated)" labelling in one shared constant so it cannot be dropped accidentally.