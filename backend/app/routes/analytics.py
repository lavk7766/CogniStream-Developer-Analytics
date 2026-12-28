from datetime import date
from typing import Optional

from fastapi import APIRouter, Query

from app.database import get_clickhouse_client

router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"],
)

ALLOWED_SOURCES = {"github", "slack", "vscode"}


def build_filters(
    start_date: Optional[date],
    end_date: Optional[date],
    source: Optional[str],
    user_id: Optional[str],
    project_id: Optional[str],
):
    conditions = []
    params = {}

    if start_date:
        conditions.append("event_timestamp >= {start_date:Date}")
        params["start_date"] = start_date

    if end_date:
        conditions.append(
            "event_timestamp < addDays({end_date:Date}, 1)"
        )
        params["end_date"] = end_date

    if source:
        normalized_source = source.lower()
        if normalized_source not in ALLOWED_SOURCES:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=400,
                detail="Unsupported source. Use github, slack or vscode.",
            )
        conditions.append("lower(source) = {source:String}")
        params["source"] = normalized_source

    if user_id:
        conditions.append("user_id = {user_id:String}")
        params["user_id"] = user_id

    if project_id:
        conditions.append("project_id = {project_id:String}")
        params["project_id"] = project_id

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )

    return where_clause, params


def query_filters(
    start_date: Optional[date],
    end_date: Optional[date],
    source: Optional[str],
    user_id: Optional[str],
    project_id: Optional[str],
):
    if start_date and end_date and start_date > end_date:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be after end_date.",
        )

    return build_filters(
        start_date, end_date, source, user_id, project_id
    )


@router.get("/overview")
def analytics_overview(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    source: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    project_id: Optional[str] = Query(None),
):
    where, params = query_filters(
        start_date, end_date, source, user_id, project_id
    )

    client = get_clickhouse_client()
    try:
        result = client.query(
            f"""
            SELECT
                count() AS total_events,
                uniqExact(user_id) AS active_developers,
                max(ingested_at) AS last_updated
            FROM cognistream.processed_events
            {where}
            """,
            parameters=params,
        )

        total_events, active_developers, last_updated = result.result_rows[0]

        return {
            "total_events": total_events,
            "active_developers": active_developers,
            "last_updated": (
                last_updated.isoformat() if last_updated else None
            ),
        }
    finally:
        client.close()


@router.get("/activity")
def analytics_activity(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    source: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    project_id: Optional[str] = Query(None),
):
    where, params = query_filters(
        start_date, end_date, source, user_id, project_id
    )

    client = get_clickhouse_client()
    try:
        daily_result = client.query(
            f"""
            SELECT
                toString(event_date) AS date,
                event_source,
                count() AS events
            FROM
            (
                SELECT
                    toDate(event_timestamp) AS event_date,
                    lower(source) AS event_source
                FROM cognistream.processed_events
                {where}
            )
            GROUP BY event_date, event_source
            ORDER BY event_date, event_source
            """,
            parameters=params,
        )

        totals_result = client.query(
            f"""
            SELECT
                event_source AS source,
                count() AS events
            FROM
            (
                SELECT
                    lower(source) AS event_source
                FROM cognistream.processed_events
                {where}
            )
            GROUP BY event_source
            ORDER BY event_source
            """,
            parameters=params,
        )

        daily = {}
        for event_date, event_source, count in daily_result.result_rows:
            daily.setdefault(event_date, {})[event_source] = count

        return {
            "daily": [
                {"date": event_date, **counts}
                for event_date, counts in sorted(daily.items())
            ],
            "source_totals": [
                {"source": event_source, "events": count}
                for event_source, count in totals_result.result_rows
            ],
        }
    finally:
        client.close()


@router.get("/context-switching")
def analytics_context_switching(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    source: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    project_id: Optional[str] = Query(None),
):
    # Source is intentionally ignored: context switching requires
    # comparing events across all three active sources.
    where, params = query_filters(
        start_date, end_date, None, user_id, project_id
    )

    client = get_clickhouse_client()
    try:
        result = client.query(
            f"""
            WITH ordered_events AS
            (
                SELECT
                    toDate(event_timestamp) AS event_date,
                    user_id,
                    event_id,
                    lower(source) AS event_source,
                    lagInFrame(
                        lower(source),
                        1,
                        ''
                    ) OVER
                    (
                        PARTITION BY user_id, toDate(event_timestamp)
                        ORDER BY event_timestamp, event_id
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) AS previous_source
                FROM cognistream.processed_events
                {where}
                {"AND" if where else "WHERE"}
                    lower(source) IN ('github', 'slack', 'vscode')
            )
            SELECT
                toString(event_date) AS date,
                countIf(
                    previous_source != ''
                    AND previous_source != event_source
                ) AS switches
            FROM ordered_events
            GROUP BY event_date
            ORDER BY event_date
            """,
            parameters=params,
        )

        daily_counts = {
            event_date: count
            for event_date, count in result.result_rows
        }

        daily = []

        if start_date and end_date:
            current_date = start_date
            while current_date <= end_date:
                date_key = current_date.isoformat()
                daily.append({
                    "date": date_key,
                    "switches": daily_counts.get(date_key, 0),
                })
                from datetime import timedelta
                current_date += timedelta(days=1)
        else:
            daily = [
                {"date": event_date, "switches": count}
                for event_date, count in sorted(daily_counts.items())
            ]

        return {
            "total_switches": sum(
                item["switches"] for item in daily
            ),
            "daily": daily,
        }
    finally:
        client.close()
