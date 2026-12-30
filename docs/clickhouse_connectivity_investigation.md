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
