
# CogniStream Developer Analytics Dashboard

## Overview

The Developer Analytics Dashboard provides insights into developer activity using event data collected from GitHub, Slack, Jira, and VSCode.

It uses Streamlit and Plotly to present developer activity, session analysis, activity duration, inactivity gaps, task-switch proxies, and data quality metrics.

## Technologies

- Python
- Streamlit
- Pandas
- Plotly
- ClickHouse
- Unittest

## Project Structure

- `app.py` - Main dashboard interface, KPI cards, filters, and charts.
- `data.py` - Loads and prepares event data.
- `metrics.py` - Calculates sessions, duration, interruptions, and task-switch proxies.
- `README.md` - Dashboard documentation.

## Installation and Execution

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the dashboard:

```powershell
python -m streamlit run dashboard\app.py
```

Open:

http://localhost:8501

## Dashboard Sections

1. **Overview:** High-level developer activity KPIs.
2. **Developer Activity:** Developer activity and event distributions.
3. **Session Analysis:** Session counts, start times, end times, elapsed spans, and event counts.
4. **Activity Duration:** Available recorded event-duration information.
5. **Interruption Analysis:** Long inactivity gaps between consecutive events.
6. **Task Switching:** Project and source transitions.
7. **Data Quality:** Valid, invalid, and duplicate event statistics.

## Metric Definitions

### Developer Sessions

Events are grouped by developer and timestamp.

A new session starts when the gap between consecutive events exceeds 30 minutes.

- Session start: First event timestamp.
- Session end: Last event timestamp.
- Elapsed session span: End time minus start time.
- Event count: Number of events in the session.

Elapsed session span is not actual working time.

### Recorded Activity Duration

The dashboard uses the available `duration_seconds` field.

Missing duration values are excluded rather than treated as zero.

Recorded event duration does not represent total developer working time. Duration coverage may be incomplete.

### Interruption Proxies

An inactivity gap greater than 30 minutes between consecutive events from the same developer is flagged.

These gaps are indicators of inactivity in the recorded event stream, not confirmed interruptions.

### Task-Switch Proxies

- Project transition: Change in project ID between consecutive events.
- Source transition: Change in event source between consecutive events.

These transitions indicate changes in recorded activity context. They do not necessarily represent actual cognitive task switching.

## Filters and Visualizations

The dashboard provides filters for developer, source, project, and date selection.

It uses KPI cards, charts, and tables to summarize the selected event data.

## Data Quality

The dashboard displays:

- Original event count.
- Valid processed event count.
- Invalid event count.
- Duplicate event count.

## Limitations

- Results depend on the completeness of the collected event data.
- Elapsed session span is not actual working duration.
- Recorded duration may be incomplete.
- Inactivity gaps are proxies, not confirmed interruptions.
- Project and source transitions are proxies, not confirmed task switches.
- Filtered results represent only the selected data.

## Testing

Run dashboard-specific tests:

```powershell
python -m unittest tests.test_dashboard_metrics -v
```

Run the complete test suite:

```powershell
python -m unittest discover -s tests -v
```
