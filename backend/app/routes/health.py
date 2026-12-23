from fastapi import APIRouter, HTTPException

from app.database import check_clickhouse_connection

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CogniStream API"
    }


@router.get("/health/database")
def database_health_check():
    try:
        connected = check_clickhouse_connection()

        if not connected:
            raise RuntimeError("Unexpected database response")

        return {
            "status": "healthy",
            "database": "ClickHouse"
        }

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "ClickHouse",
                "message": str(exc)
            }
        ) from exc
