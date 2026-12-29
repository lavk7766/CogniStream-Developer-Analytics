
"""Read-only ClickHouse connection health checks."""

import logging
from typing import Any

logger = logging.getLogger("cognistream.clickhouse_health")


def check_clickhouse_connection(
    client: Any,
    timeout: float = 3.0,
) -> dict[str, str]:
    """Check connectivity and retrieve basic server information."""

    if timeout <= 0:
        raise ValueError("Ping timeout must be positive.")

    logger.info("Checking ClickHouse server connectivity.")

    if not client.ping(timeout=timeout):
        raise ConnectionError(
            "ClickHouse server did not respond to the ping."
        )

    result = client.query(
        "SELECT version(), currentDatabase()"
    )

    rows = getattr(result, "result_rows", None)

    if not rows or len(rows[0]) != 2:
        raise RuntimeError(
            "ClickHouse server information query returned no valid result."
        )

    version, database = rows[0]

    logger.info(
        "ClickHouse connection successful. Version: %s, database: %s",
        version,
        database,
    )

    return {
        "status": "success",
        "server_version": str(version),
        "database": str(database),
    }
