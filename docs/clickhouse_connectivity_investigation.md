# ClickHouse Connectivity Investigation

**Investigation date:** 30 December 2026
**Investigated by:** Ankush Pal
**Role:** Frontend & BI Dashboard Developer
**Branch:** `ankush-pal`

## 1. Objective

Investigate the ClickHouse connectivity issue affecting the CogniStream analytics dashboard and identify the next steps required to restore live analytics access.

## 2. Observed System Status

| Component | Observed Status |
|---|---|
| FastAPI service | Healthy |
| ClickHouse database health | Unhealthy |
| Analytics overview endpoint | HTTP 500 |
| ClickHouse connection | Connection timeout |
| Git repository | Clean and synchronized before investigation |

## 3. Connectivity Findings

The backend attempted to connect to the shared ClickHouse host:

- Host: `100.105.31.122`
- Port: `8123`
- Protocol: HTTP

The database health endpoint returned a connection timeout.

The overview endpoint also failed because it depends on ClickHouse.

A TCP connection attempt from WSL to port 8123 timed out.

The Tailscale CLI was unavailable inside WSL. Windows-side Tailscale connectivity checks have not yet been completed.

## 4. Current Assessment

The FastAPI application itself starts successfully, but it cannot currently access the shared ClickHouse service.

The exact root cause has not been established.

Potential areas requiring investigation:

- Availability of Manash's host machine.
- Windows Tailscale connectivity and peer status.
- ClickHouse container or service availability.
- ClickHouse HTTP port exposure on port 8123.
- Network connectivity between the two machines.

No backend configuration or application code was changed during this investigation.

## 5. Data Freshness

The previous successful analytics validation reported the latest available data timestamp as 21 December 2026.

The current connectivity failure prevents a fresh verification of ClickHouse data.

## 6. Next Investigation Steps

1. Verify the shared host's availability through Windows Tailscale.
2. Test connectivity to `100.105.31.122:8123` from Windows PowerShell.
3. Coordinate with Manash to verify the ClickHouse container and HTTP service.
4. Recheck `/health/database` after connectivity is restored.
5. Recheck the overview, activity and context-switching endpoints.
6. Verify whether new events have reached ClickHouse.
7. Update the team with the findings and any required pipeline-side actions.

## 7. Investigation Outcome

**Status: Pending external connectivity verification.**

The issue has been identified and documented. Restoration of ClickHouse connectivity and verification of fresh ingestion remain outstanding.

## 8. Follow-up Investigation — 31 December 2026

Further connectivity checks were performed from Windows and WSL.

### 8.1 Windows Tailscale and TCP Checks

- Tailscale successfully reached `100.105.31.122` through a DERP relay.
- A direct peer connection was not established during the test.
- Windows `Test-NetConnection` to port `8123` returned `TcpTestSucceeded: True`.

### 8.2 WSL Connectivity Checks

- TCP connectivity to `100.105.31.122:8123` succeeded using `nc`.
- HTTP requests to `/` and `/ping` were reset by the remote peer.
- HTTPS requests were also reset.
- FastAPI database health continued to report `ConnectionResetError(104, 'Connection reset by peer')`.

These results establish TCP reachability but do not establish that the ClickHouse HTTP service is responding correctly.

### 8.3 Frontend and CORS Error Handling

The browser initially reported a CORS failure when the analytics overview endpoint returned HTTP 500.

The CORS middleware was moved to wrap the complete FastAPI application so that unhandled server-error responses also receive the required CORS headers.

The frontend API error handling was also improved to provide clearer messages for server and database health errors.

Verification results:

- `/health` returned HTTP 200 with the expected CORS header.
- `/health/database` returned HTTP 503 while ClickHouse remained unavailable.
- `/api/v1/analytics/overview` returned HTTP 500 with the expected CORS header.
- The React dashboard correctly displayed mock data and the HTTP 500 fallback message.
- Backend tests: 11 passed, 1 non-blocking deprecation warning.
- Frontend lint: 0 warnings and 0 errors.
- Frontend production build: successful, with an existing large-bundle warning.

Code changes were committed and pushed to `ankush-pal`:

- Commit: `b473152`
- Message: `fix(api): preserve CORS headers on server errors`

### 8.4 Remote Service Diagnostics Still Required

The local Docker Desktop Linux engine was unavailable on Stella during the investigation. Therefore, local Docker commands could not verify Manash's remote ClickHouse container.

Manash needs to verify the following directly on his machine:

1. Whether `cognistream-clickhouse` is running.
2. Whether its HTTP service is listening on port `8123`.
3. Whether the container port is correctly exposed through the Tailscale Serve configuration.
4. Whether the container logs show service or connection errors.

### 8.5 Updated Assessment

The CORS issue affecting browser access to backend error responses has been fixed and verified.

The ClickHouse connectivity issue remains unresolved. Windows and WSL can establish TCP connectivity to the shared host, but HTTP and HTTPS requests are reset by the remote endpoint.

The root cause has not been established. Fresh ingestion and current data availability also remain unverified.

## 9. Updated Investigation Outcome

**Status: Partially resolved — frontend/backend error handling fixed; remote ClickHouse connectivity pending.**

The dashboard now handles backend failures correctly without presenting mock data as live data. Restoration of the remote ClickHouse service and verification of fresh ingestion require further investigation on Manash's machine.

## 10. January 1, 2027 — API retry after backend startup

### Backend startup
- Started the FastAPI backend locally using Uvicorn.
- Application startup completed successfully.
- Uvicorn was listening on `0.0.0.0:8000`.

### API verification attempt
Retried the following endpoints from WSL:

- `GET /health/database`
- `GET /api/v1/analytics/overview`

Both requests timed out after approximately 20 seconds with curl error 28 and zero response bytes.

### Current assessment
- Backend process startup succeeded.
- API responsiveness was not confirmed during this attempt.
- The timeout does not establish whether the cause is ClickHouse connectivity, query execution, or another backend issue.
- Latest known overview timestamp remains December 21, 2026, from the previous successful validation.
- Fresh ingestion after December 21 remains unverified.

### Next investigation
Resume the investigation on January 2:
1. Inspect backend terminal logs while requesting the endpoints.
2. Check ClickHouse responsiveness independently.
3. Investigate the API timeout before changing backend configuration.
4. Verify whether new events have arrived.
5. Update validation documentation after successful checks.

## 11. January 2, 2027 — Fresh ingestion and API verification

### Backend and database checks
- FastAPI database health returned HTTP 200.
- ClickHouse database status: healthy.
- Analytics overview returned HTTP 200.
- Latest overview: 154 total events and 7 active developers.
- Latest API update timestamp: `2027-01-02T07:52:57.616000`.

### Fresh ingestion confirmation
Manash reported that a fresh batch of 75 synthetic events was manually inserted into ClickHouse.

- Previous total: 79 events.
- New total: 154 events.
- Latest event timestamp: December 31, 2026.
- Latest ingestion date: January 2, 2027.
- Zero duplicate IDs reported in both raw and processed tables.
- Manash reported that all 143 automated tests passed.

### Analytics API verification
For the date range December 15–31, 2026:

| Metric | Result |
|---|---:|
| Total events in selected range | 127 |
| GitHub | 44 |
| Slack | 40 |
| VS Code | 42 |
| Jira | 1 |
| Context switches | 48 |

The source totals sum to 127. The three active source views sum to 126 because Jira is excluded from those views.

### Operational assessment
- The January 1 API timeout was no longer reproducible during the January 2 verification.
- Fresh manual synthetic ingestion is confirmed.
- Automated scheduling and live-source ingestion have not yet been verified.
- Manash reported 18.90% memory utilization on January 2 and no recurrence of the previously observed background-merge `MEMORY_LIMIT_EXCEEDED` warning in the inspected logs after December 31; monitoring continues.

**Status: API and database verification passed; fresh manual ingestion confirmed. Automated ingestion remains unverified.**
