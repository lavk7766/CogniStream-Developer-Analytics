
"""Run a read-only ClickHouse connection health check."""

import logging

from ingestion.common.clickhouse_connection import (
    create_clickhouse_client,
)
from ingestion.common.clickhouse_health import (
    check_clickhouse_connection,
)


logger = logging.getLogger("cognistream.clickhouse_check")


def main() -> None:
    client = create_clickhouse_client()

    try:
        result = check_clickhouse_connection(client)

        print("ClickHouse connection successful!")
        print(f"Server version: {result['server_version']}")
        print(f"Database: {result['database']}")

    except Exception:
        logger.exception("ClickHouse connection check failed.")
        raise

    finally:
        client.close()


if __name__ == "__main__":
    main()
