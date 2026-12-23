# CogniStream — End-to-End Integration Acceptance Checklist

**Prepared by:** Lav Kumar
**Date:** 21 December 2026
**Status:** Draft — Pending Team Review

## 1. Ingestion Acceptance

- [ ] Active source list approved by the team.
- [ ] Ingestion runner executes successfully.
- [ ] Unified payload follows the approved ActivityEvent schema.
- [ ] Required fields are validated.
- [ ] Timestamps are timezone-aware and normalized to UTC.
- [ ] Invalid events produce identifiable errors.
- [ ] Duplicate event policy is agreed and tested.

## 2. ClickHouse Acceptance

- [ ] Remote ClickHouse connectivity verified.
- [ ] raw_events schema confirmed.
- [ ] Raw event insertion tested.
- [ ] Raw payload preserves normalized event fields.
- [ ] Transformation reads raw events successfully.
- [ ] Required field and source validation succeeds.
- [ ] Duplicate handling is verified.
- [ ] Valid events are inserted into processed_events.
- [ ] Inserted records can be queried and reconciled.

## 3. Airflow Acceptance

- [ ] Airflow environment setup documented.
- [ ] DAG dependencies are defined.
- [ ] Ingestion task executes successfully.
- [ ] ClickHouse loading task executes successfully.
- [ ] Transformation task executes successfully.
- [ ] Retries and failure handling are tested.
- [ ] Pipeline execution logs are available.

## 4. FastAPI Acceptance

- [x] Root endpoint responds successfully.
- [x] General health endpoint responds successfully.
- [x] Database health endpoint logic has mocked success/failure tests.
- [ ] Live ClickHouse health check verified.
- [ ] Analytics overview endpoint implemented and tested.
- [ ] Activity endpoint implemented and tested.
- [ ] Session endpoint implemented and tested.
- [ ] Context-switch endpoint implemented and tested.
- [ ] API responses follow the approved contract.

## 5. React Dashboard Acceptance

- [ ] Dashboard API mapping approved.
- [ ] Live API data replaces mock data.
- [ ] KPI values reconcile with database queries.
- [ ] Activity charts display API data correctly.
- [ ] Loading, empty and error states are handled.
- [ ] Dashboard filters work with API parameters.

## 6. End-to-End Acceptance

- [ ] One ingestion run completes successfully.
- [ ] Events are inserted into raw_events.
- [ ] Validated events reach processed_events.
- [ ] FastAPI returns data derived from processed_events.
- [ ] React dashboard displays the returned data.
- [ ] Event counts reconcile across pipeline stages.
- [ ] Failure and retry behavior is verified.
- [ ] Evidence, logs and test results are recorded.

## 7. Known Dependencies and Blockers

- Jira source scope requires team confirmation.
- Source naming conventions require approval.
- duration_seconds and project_id handling require confirmation.
- Remote ClickHouse availability depends on Manash's server and Tailscale connection.
- Automated ingestion-to-ClickHouse insertion remains pending.
- Airflow DAG implementation remains pending.
- Live dashboard integration remains pending.

**Note:** Checked items reflect currently verified implementation or tests.
Unverified items remain pending until demonstrated.
