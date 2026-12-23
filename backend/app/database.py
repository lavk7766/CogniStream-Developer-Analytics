import clickhouse_connect

from app.config import settings


def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host=settings.CLICKHOUSE_HOST,
        port=settings.CLICKHOUSE_PORT,
        username=settings.CLICKHOUSE_USER,
        password=settings.CLICKHOUSE_PASSWORD,
        database=settings.CLICKHOUSE_DATABASE,
        connect_timeout=10,
        send_receive_timeout=30,
    )


def check_clickhouse_connection():
    client = get_clickhouse_client()

    try:
        result = client.query("SELECT 1")
        return result.result_rows[0][0] == 1
    finally:
        client.close()
