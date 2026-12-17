import os
from pathlib import Path

import clickhouse_connect
from dotenv import load_dotenv


# Load database credentials
project_root = Path(__file__).resolve().parents[1]
load_dotenv(project_root / ".env")


def main():
    client = None

    try:
        username = os.getenv("CLICKHOUSE_USER")
        password = os.getenv("CLICKHOUSE_PASSWORD")

        if not username or not password:
            raise ValueError("Database credentials are missing.")

        # Connect to ClickHouse
        client = clickhouse_connect.get_client(
            host="localhost",
            port=8123,
            username=username,
            password=password,
            database="cognistream"
        )

        print("ClickHouse connection successful!")

        version = client.query(
            "SELECT version()"
        ).result_rows[0][0]

        database = client.query(
            "SELECT currentDatabase()"
        ).result_rows[0][0]

        raw_count = client.query(
            "SELECT count() FROM cognistream.raw_events"
        ).result_rows[0][0]

        processed_count = client.query(
            "SELECT count() FROM cognistream.processed_events"
        ).result_rows[0][0]

        print(f"ClickHouse Version: {version}")
        print(f"Database: {database}")
        print(f"Raw Records: {raw_count}")
        print(f"Processed Records: {processed_count}")

        print("Database connectivity test: PASS")

    except Exception as error:
        print(f"Database connectivity test: FAIL - {error}")
        raise SystemExit(1)

    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
