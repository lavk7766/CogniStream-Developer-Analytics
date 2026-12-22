
import json
from pathlib import Path

import polars as pl


# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Input datasets
FILES = [
    PROJECT_ROOT / "data/generated/github_events.json",
    PROJECT_ROOT / "data/generated/slack_events.json",
    PROJECT_ROOT / "data/generated/vscode_events.json",
]


def load_all_events():
    """Load events from all three JSON datasets."""

    all_events = []

    for file_path in FILES:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {file_path}"
            )

        with file_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        if isinstance(payload, dict):
            events = payload.get("events", [])
        elif isinstance(payload, list):
            events = payload
        else:
            raise ValueError(
                f"Unsupported JSON format: {file_path}"
            )

        if not isinstance(events, list):
            raise ValueError(
                f"'events' must be a list: {file_path}"
            )

        # Keep dictionary records only
        for event in events:
            if isinstance(event, dict):
                all_events.append(event)

    return all_events


def main():

    print("=" * 65)
    print("COGNISTREAM - DEVELOPER ACTIVITY ANALYTICS")
    print("=" * 65)

    # 1. Load data
    events = load_all_events()

    print("\n1. DATASET OVERVIEW")
    print("-" * 35)
    print(f"Total events loaded: {len(events)}")

    # 2. Create Polars DataFrame
    df = pl.DataFrame(
        [
            {
                "event_id": event.get("event_id"),
                "user_id": event.get("user_id"),
                "source": event.get("source"),
                "event_type": event.get("event_type"),
                "timestamp": event.get("timestamp"),
                "project_id": event.get("project_id"),
            }
            for event in events
        ]
    )

    print(f"DataFrame rows: {df.height}")
    print(f"DataFrame columns: {df.width}")

    # 3. Source-wise activity
    print("\n2. SOURCE-WISE ACTIVITY")
    print("-" * 35)

    source_summary = (
        df.group_by("source")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("total_events", descending=True)
    )

    print(source_summary)

    # 4. Developer-wise activity
    print("\n3. DEVELOPER-WISE ACTIVITY")
    print("-" * 35)

    developer_summary = (
        df.group_by("user_id")
        .agg(
            pl.len().alias("total_events"),
            pl.col("source").n_unique().alias("sources_used"),
        )
        .sort("total_events", descending=True)
    )

    print(developer_summary)

    # 5. Event-type analysis
    print("\n4. EVENT-TYPE ANALYSIS")
    print("-" * 35)

    event_summary = (
        df.group_by("event_type")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("total_events", descending=True)
    )

    print(event_summary)

    # 6. Daily activity
    print("\n5. DAILY ACTIVITY")
    print("-" * 35)

    daily_df = df.with_columns(
        pl.col("timestamp")
        .str.slice(0, 10)
        .alias("event_date")
    )

    daily_summary = (
        daily_df.group_by("event_date")
        .agg(
            pl.len().alias("total_events"),
            pl.col("user_id").n_unique().alias("active_developers"),
        )
        .sort("event_date")
    )

    print(daily_summary)

    # 7. Project-wise activity
    print("\n6. PROJECT-WISE ACTIVITY")
    print("-" * 35)

    project_summary = (
        df.group_by("project_id")
        .agg(
            pl.len().alias("total_events"),
            pl.col("user_id").n_unique().alias("active_developers"),
        )
        .sort("total_events", descending=True)
    )

    print(project_summary)

    # 8. Final summary
    print("\n7. FINAL ANALYTICS SUMMARY")
    print("-" * 35)

    print(f"Total events: {df.height}")
    print(f"Unique developers: {df['user_id'].n_unique()}")
    print(f"Unique sources: {df['source'].n_unique()}")
    print(f"Unique event types: {df['event_type'].n_unique()}")
    print(f"Unique projects: {df['project_id'].n_unique()}")

    print("\n" + "=" * 65)
    print("DEVELOPER ACTIVITY ANALYTICS COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
