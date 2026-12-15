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
| Aditya Singh Bisht | `aditya-data-ingestion` |
| Manash Mandal | `manash-data-engineering` |
| Ankush Pal | `ankush-dashboard` |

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

Clone the repository:

```bash
git clone https://github.com/lavk7766/CogniStream-Developer-Analytics.git
cd CogniStream-Developer-Analytics
```

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install Python dependencies once `requirements.txt` is prepared:

```bash
pip install -r requirements.txt
```

Frontend setup will be documented in the frontend directory after the React application is configured.

Service-specific setup instructions for Airflow, ClickHouse, and FastAPI will be added as their configurations are finalized.

## 12. Project Status

**Current stage:** Project planning, architecture definition, and development setup.

Implementation status for individual modules will be updated as development progresses.

---

**Repository:** [CogniStream — Developer Analytics](https://github.com/lavk7766/CogniStream-Developer-Analytics)

**Project Team:** Lav Kumar, Aditya Singh Bisht, Manash Mandal, Ankush Pal