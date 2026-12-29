import os
from pathlib import Path

import clickhouse_connect
import polars as pl
from dotenv import load_dotenv


# Load database credentials
project_root = Path(__file__).resolve().parents[1]
load_dotenv(project_root / ".env")


VALID_SOURCES = [
    "GitHub",
    "Slack",
    "VSCode",
    "Jira",
]

SOURCE_MAPPING = {
    "github": "GitHub",
    "slack": "Slack",
    "vscode": "VSCode",
    "jira": "Jira",
}


# Step 1: Retrieve raw events from ClickHouse
def fetch_raw_events():

    username = os.getenv("CLICKHOUSE_USER")
    password = os.getenv("CLICKHOUSE_PASSWORD")

    if not username or not password:
        raise ValueError("Database credentials are missing.")

    client = clickhouse_connect.get_client(
        host="localhost",
        port=8123,
        username=username,
        password=password,
        database="cognistream"
    )

    try:
        query = """
        SELECT
            toString(raw_record_id) AS raw_record_id,
            source,
            raw_payload,
            ingested_at
        FROM cognistream.raw_events
        ORDER BY ingested_at, raw_record_id
        """

        result = client.query(query)

        return pl.DataFrame(
            result.result_rows,
            schema={
                "raw_record_id": pl.String,
                "source": pl.String,
                "raw_payload": pl.String,
                "ingested_at": pl.Datetime("us")
            },
            orient="row"
        )

    finally:
        client.close()


# Step 2: Extract JSON fields
def extract_event_fields(raw_events):

    event_schema = pl.Struct([
        pl.Field("event_id", pl.String),
        pl.Field("user_id", pl.String),
        pl.Field("project_id", pl.String),
        pl.Field("event_type", pl.String),
        pl.Field("timestamp", pl.String),
        pl.Field("duration_seconds", pl.Int64)
    ])

    structured_events = (
        raw_events
        .with_columns(
            pl.col("raw_payload")
            .str.json_decode(dtype=event_schema)
            .alias("event_data")
        )
        .unnest("event_data")
        .rename({
            "timestamp": "event_timestamp"
        })
        .select([
            "event_id",
            "user_id",
            "project_id",
            "source",
            "event_type",
            "event_timestamp",
            "duration_seconds",
            "ingested_at"
        ])
        .sort("event_id")
    )

    return structured_events


# Step 3: Clean and validate events
def clean_events(structured_events):

    original_count = structured_events.height

    required_fields = [
        "event_id",
        "user_id",
        "source",
        "event_type",
        "event_timestamp"
    ]

    string_columns = [
        "event_id",
        "user_id",
        "project_id",
        "source",
        "event_type",
        "event_timestamp"
    ]

    # Remove unnecessary whitespace
    cleaned = structured_events.with_columns([
        pl.col(column).str.strip_chars()
        for column in string_columns
    ])

    # Convert timestamp strings into UTC datetime
    cleaned = cleaned.with_columns(
        pl.col("event_timestamp")
        .str.to_datetime(
            format="%+",
            time_zone="UTC",
            strict=False
        )
        .alias("event_timestamp")
    )

    # Remove records with missing required fields
    cleaned = cleaned.drop_nulls(
        subset=required_fields
    )

    # Remove empty required string fields
    cleaned = cleaned.filter(
        (pl.col("event_id") != "") &
        (pl.col("user_id") != "") &
        (pl.col("source") != "") &
        (pl.col("event_type") != "")
    )

    # Standardize activity source names
    cleaned = cleaned.with_columns(
        pl.col("source")
        .str.to_lowercase()
        .replace(SOURCE_MAPPING)
        .alias("source")
    )

    # Validate activity sources
    cleaned = cleaned.filter(
        pl.col("source").is_in(VALID_SOURCES)
    )

    # Validate duration values
    cleaned = cleaned.filter(
        pl.col("duration_seconds").is_null() |
        pl.col("duration_seconds").is_between(
            0, 4294967295
        )
    )

    # Match ClickHouse UInt32 duration type
    cleaned = cleaned.with_columns(
        pl.col("duration_seconds").cast(pl.UInt32)
    )

    invalid_count = original_count - cleaned.height

    # Remove duplicate events
    before_deduplication = cleaned.height

    cleaned = cleaned.unique(
        subset=["source", "event_id"],
        keep="first",
        maintain_order=True
    )

    duplicate_count = (
        before_deduplication - cleaned.height
    )

    cleaned = cleaned.sort("event_id")

    statistics = {
        "original_records": original_count,
        "valid_records": cleaned.height,
        "invalid_records_removed": invalid_count,
        "duplicate_records_removed": duplicate_count,
        "total_records_removed": (
            original_count - cleaned.height
        )
    }

    return cleaned, statistics


# Step 4: Display transformation results
def main():

    raw_events = fetch_raw_events()

    print("Raw Developer Activity Events:")
    print(raw_events)

    print(f"\nTotal Raw Records: {raw_events.height}")

    structured_events = extract_event_fields(raw_events)

    print("\nStructured Developer Activity Events:")

    with pl.Config(
        tbl_cols=-1,
        tbl_width_chars=180,
        fmt_str_lengths=40
    ):
        print(structured_events)

    print(
        f"\nTotal Structured Records: "
        f"{structured_events.height}"
    )

    cleaned_events, statistics = clean_events(
        structured_events
    )

    print("\nCleaned Developer Activity Events:")

    with pl.Config(
        tbl_cols=-1,
        tbl_width_chars=180,
        fmt_str_lengths=40
    ):
        print(cleaned_events)

    print("\nData Quality Summary:")

    for key, value in statistics.items():
        print(f"{key}: {value}")

    print("\nFinal DataFrame Schema:")
    print(cleaned_events.schema)

        # Step 5: Save cleaned events as a Parquet dataset
    output_dir = project_root / "data" / "processed"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "cleaned_developer_events.parquet"

    cleaned_events.write_parquet(output_file)

    print(f"\nCleaned dataset saved successfully: {output_file}")

    # Step 6: Verify saved dataset
    verified_events = pl.read_parquet(output_file)

    duplicate_count = (
        verified_events
        .group_by(["source", "event_id"])
        .len()
        .filter(pl.col("len") > 1)
        .height
    )

    print("\nParquet Verification:")
    print(f"Saved records: {verified_events.height}")
    print(f"Duplicate records: {duplicate_count}")
    print(f"Schema matches: {verified_events.schema == cleaned_events.schema}")

    if verified_events.height != cleaned_events.height:
        raise RuntimeError("Saved record count does not match cleaned record count.")

    if duplicate_count != 0:
        raise RuntimeError("Duplicate records found in saved dataset.")

    if verified_events.schema != cleaned_events.schema:
        raise RuntimeError("Saved dataset schema does not match.")

if __name__ == "__main__":
    main()
