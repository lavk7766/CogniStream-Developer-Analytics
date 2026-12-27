
import logging
from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.database import get_clickhouse_client


logger = logging.getLogger(__name__)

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
        normalized_source = source.strip().lower()

        if normalized_source not in ALLOWED_SOURCES:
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
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be after end_date.",
        )

    return build_filters(
        start_date,
        end_date,
        source,
        user_id,
        project_id,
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

    try:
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

            total_events, active_developers, last_updated = (
                result.result_rows[0]
            )

            return {
                "total_events": total_events,
                "active_developers": active_developers,
                "last_updated": (
                    last_updated.isoformat()
                    if last_updated
                    else None
                ),
            }

        finally:
            client.close()

    except Exception as exc:
        logger.exception("Analytics overview query failed")
        raise HTTPException(
            status_code=503,
            detail="Analytics service is temporarily unavailable.",
        ) from exc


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

    try:
        client = get_clickhouse_client()

        try:
            daily_result = client.query(
                f"""
                SELECT
                    toString(toDate(event_timestamp)) AS date,
                    lower(source) AS event_source,
                    count() AS events
                FROM cognistream.processed_events
                {where}
                GROUP BY
                    toDate(event_timestamp),
                    lower(source)
                ORDER BY
                    toDate(event_timestamp),
                    lower(source)
                """,
                parameters=params,
            )

            totals_result = client.query(
                f"""
                SELECT
                    lower(source) AS event_source,
                    count() AS events
                FROM cognistream.processed_events
                {where}
                GROUP BY lower(source)
                ORDER BY lower(source)
                """,
                parameters=params,
            )

            daily = {}

            for event_date, event_source, event_count in (
                daily_result.result_rows
            ):
                daily.setdefault(event_date, {})[event_source] = event_count

            return {
                "daily": [
                    {"date": event_date, **counts}
                    for event_date, counts in sorted(daily.items())
                ],
                "source_totals": [
                    {
                        "source": event_source,
                        "events": event_count,
                    }
                    for event_source, event_count
                    in totals_result.result_rows
                ],
            }

        finally:
            client.close()

    except Exception as exc:
        logger.exception("Analytics activity query failed")
        raise HTTPException(
            status_code=503,
            detail="Analytics service is temporarily unavailable.",
        ) from exc
