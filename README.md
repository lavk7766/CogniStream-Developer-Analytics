# CogniStream — Developer Flow-State & Cognitive Load Analytics

An analytics platform designed to collect, process, and visualize developer activity data to explore work patterns, uninterrupted activity periods, and context switching.

## 1. Project Overview

**CogniStream** aims to build a data engineering and analytics pipeline that brings together developer activity events from multiple sources, processes them, and presents meaningful insights through an interactive dashboard.

The platform is designed around four major stages:

1. **Data Ingestion:** Collect developer activity events from GitHub, Slack, Jira, and VS Code using Python-based mock APIs and data sources.
2. **Data Processing:** Clean, validate, transform, and organize event data using Python, Polars, and ClickHouse.
3. **Pipeline Orchestration & Backend:** Automate workflows using Apache Airflow and expose processed analytics through FastAPI.
4. **Visualization:** Present developer activity patterns, KPIs, uninterrupted activity blocks, and context-switching trends through React and Tremor.js.

> **Important:** Flow-state and cognitive workload are explored through activity-based indicators and proxies. These metrics do not directly measure a person's mental state or provide a psychological or medical assessment.

## 2. Project Objectives

- Collect developer activity data from multiple platforms.
- Build Python-based data ingestion modules.
- Create a consistent event schema across data sources.
- Automate data workflows using Apache Airflow.
- Store and process structured event data in ClickHouse.
- Use Polars for efficient data cleaning and transformation.
- Calculate uninterrupted activity blocks and context-switching metrics.
- Develop FastAPI endpoints for analytics access.
- Build an interactive React dashboard using Tremor.js.
- Provide understandable visual insights into developer activity patterns.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Data Ingestion | Python, Mock APIs, JSON |
| Workflow Orchestration | Apache Airflow |
| Backend | FastAPI |
| Database | ClickHouse |
| Data Processing | Polars, Pandas |
| Frontend | React.js |
| Dashboard Visualization | Tremor.js |
| API Communication | REST API |
| Version Control | Git and GitHub |

## 4. System Architecture

```text
Developer Activity Sources
 GitHub | Slack | Jira | VS Code
              |
              v
     Python Data Ingestion
       Mock APIs / JSON
              |
              v
      Apache Airflow
      Workflow Scheduling
              |
              v
       Data Processing
       Python + Polars
              |
              v
          ClickHouse
       Structured Storage
              |
              v
         FastAPI Backend
       Analytics Endpoints
              |
              v
       React.js Frontend
          Tremor.js
              |
              v
       CogniStream Dashboard
```

## 5. Core Project Modules

### Module 1 — Data Ingestion
- Develop mock data sources for GitHub, Slack, Jira, and VS Code.
- Extract developer activity events using Python.
- Handle JSON responses and data inconsistencies.
- Implement error handling and logging.

### Module 2 — Workflow Orchestration
- Configure Apache Airflow.
- Develop DAGs for automated ingestion and processing.
- Manage task dependencies and execution schedules.
- Monitor workflow execution and failures.

### Module 3 — Data Engineering & Analytics
- Configure ClickHouse.
- Design database schemas and tables.
- Clean and transform event data using Polars.
- Remove duplicate and invalid records.
- Calculate uninterrupted activity blocks.
- Calculate context-switching metrics.
- Develop analytical SQL queries.

### Module 4 — Backend Development
- Build the FastAPI application.
- Create analytics endpoints.
- Connect FastAPI with ClickHouse.
- Provide structured responses to the frontend.
- Handle API errors and request validation.

### Module 5 — Frontend & Dashboard
- Set up the React application.
- Configure Tremor.js.
- Develop KPI cards and interactive charts.
- Visualize developer activity patterns.
- Display context-switching trends and uninterrupted activity blocks.
- Integrate the dashboard with FastAPI.

## 6. Team Members & Responsibilities

| Team Member | Role | Responsibilities |
|---|---|---|
| Lav Kumar | Team Lead & Data Pipeline Integration Engineer | Overall architecture, Apache Airflow, DAG development, FastAPI backend, component integration, PR reviews, team coordination, and daily task/progress reporting. |
| Aditya Singh Bisht | Python & API Data Ingestion Developer | Mock APIs, GitHub/Slack/Jira/VS Code data sources, Python extraction scripts, JSON handling, API error handling, and ingestion testing. |
| Manash Mandal | Data Engineer & Analytics Developer | ClickHouse, database schemas, Polars, data cleaning, transformation, SQL analytics, flow-state blocks, context-switching metrics, and data validation. |
| Ankush Pal | Frontend & BI Dashboard Developer | React.js, Tremor.js, dashboard design, KPI cards, charts, activity visualizations, FastAPI integration, and dashboard testing. |

## 7. Team Coordination & Daily Reporting

The project follows a daily task allocation and progress tracking process.

**Lav Kumar — Daily Coordination Responsibilities**

- Publish daily work allocation for all team members before work begins.
- Clearly communicate each member's tasks and expected deliverables.
- Track progress and coordinate dependencies between team members.
- Review pull requests and monitor integration progress.
- Collect each member's end-of-day progress update.
- Update the daily progress report late at night, recording:
  - Tasks assigned for the day.
  - Work actually completed by each member.
  - Pending tasks.
  - Blockers and technical issues.
  - Priorities for the next working day.

Every member is expected to update their GitHub branch and report their progress regularly.

## 8. GitHub Workflow

The team follows a branch-based collaboration workflow.

1. Each member works on their assigned feature branch.
2. Members commit and push their changes regularly.
3. Pull requests are created for completed work.
4. Changes are reviewed before merging.
5. Approved changes are integrated into the shared `main` branch.

### Suggested Branches

| Member | Branch |
|---|---|
| Lav Kumar | `lav-kumar` |
| Aditya Singh Bisht | `aditya_singh_bisht` |
| Manash Mandal | `manash` |
| Ankush Pal | `ankush-pal` |

## 9. Expected Deliverables

- Python-based data ingestion modules.
- Mock developer activity data sources.
- Apache Airflow DAGs.
- ClickHouse database schemas and tables.
- Polars-based data processing scripts.
- Analytical SQL queries and metric calculations.
- FastAPI backend and analytics endpoints.
- React and Tremor.js dashboard.
- Project documentation and setup instructions.
- Testing and validation evidence.
- Final project report and presentation.
- Final project demonstration.

## 10. Project Timeline

**Project Period:** 15 December 2026 – 14 January 2027

- Daily task allocation and progress tracking.
- Sunday is the weekly off day.
- Saturday is included as a working day.
- Development, integration, testing, documentation, and final submission are planned throughout the project period.


## 11. Getting Started

### Clone the Repository

```bash
git clone https://github.com/lavk7766/CogniStream-Developer-Analytics.git
cd CogniStream-Developer-Analytics
```

### Python Environment Setup (Windows PowerShell)

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

### Run the Python Ingestion Pipeline

Generate mock developer activity events from all four sources:

```powershell
python -m ingestion.runner --count-per-source 25 --per-page 10 --seed 42 --output data/generated/unified_events.json
```

The runner generates, extracts, normalizes and validates events before saving the unified JSON output.

### Run Unit Tests

```powershell
python -m unittest discover -s tests -v
```

The ingestion implementation includes automated tests for source generators, extraction, pagination, schema validation, error handling and the reusable ingestion runner.

### Project Configuration

The current mock ingestion pipeline does not require external API credentials.

Private configuration files such as `.env` must not be committed to GitHub.

## 12. Python Data Ingestion Implementation

The Python ingestion module currently provides mock activity data from four developer activity sources.

### Implemented Components

| Component | Implementation |
|---|---|
| Common Event Schema | ActivityEvent dataclass |
| GitHub | Mock generator and repository API adapter |
| Slack | Mock activity generator |
| Jira | Mock activity generator and optional Cloud API adapter |
| VS Code | Mock IDE activity generator |
| Shared Extraction | MockEventSourceClient |
| Pagination | Multi-page extraction and response validation |
| HTTP Handling | Timeout, retry and authentication support |
| Logging | Console and rotating file logging |
| Validation | Event-level and unified payload validation |
| Unified Runner | Combines and saves normalized events |
| Airflow Interface | Reusable run_ingestion() Python function |

### Common Event Structure

Every event follows a unified seven-field schema:

- event_id
- user_id
- source
- event_type
- timestamp
- project_id
- metadata

### Airflow-Callable Interface

The ingestion module exposes:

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

The function generates and validates events, saves the resulting JSON dataset and returns a compact execution summary.

The function is ready to be called by an Airflow task. DAG creation and orchestration remain part of the pipeline integration work.

### Generated Output

Generated JSON files are stored under:

```text
data/generated/
    github_events.json
    slack_events.json
    jira_events.json
    vscode_events.json
    unified_events.json
```

These files contain synthetic mock activity data for development, testing and integration.

## 13. Project Status

**Project Period:** 15 December 2026 – 14 January 2027

**Current Stage:** Python ingestion implementation completed; cross-team integration and remaining project modules are in progress.

### Aditya — Python Data Ingestion Progress

- Four mock activity source generators implemented.
- Common seven-field event schema implemented.
- Shared paginated extraction interface implemented.
- Event and payload validation implemented.
- Structured logging and HTTP client utilities implemented.
- Unified ingestion runner implemented.
- Reusable Airflow-callable ingestion function implemented.
- JSON output generation and validation verified.
- Airflow integration documentation prepared.

### Testing Evidence

- Full automated test suite: 105 tests passed.
- End-to-end mock ingestion: 100 events generated and validated.
- Four activity sources successfully processed.
- Twelve mock API pages successfully extracted.
- Unique event IDs verified.
- Unified JSON output successfully saved.

Other team members' implementation status will be updated as their deliverables are completed and verified.
