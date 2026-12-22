
import json
from pathlib import Path

import polars as pl


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILES = [
    PROJECT_ROOT / "data/generated/github_events.json",
    PROJECT_ROOT / "data/generated/slack_events.json",
    PROJECT_ROOT / "data/generated/vscode_events.json",
]

OUTPUT_DIR = PROJECT_ROOT / "data/analytics_output"


def load_events():
    """Load events from GitHub, Slack and VS Code."""

    all_events = []

    for file_path in INPUT_FILES:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Input file not found: {file_path}"
            )

        with file_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        events = (
            payload.get("events", [])
            if isinstance(payload, dict)
            else payload
        )

        if not isinstance(events, list):
            raise ValueError(
                f"Invalid event list in {file_path}"
            )

        for event in events:
            if isinstance(event, dict):
                all_events.append(event)

    return all_events


def create_dataframe(events):
    """Convert event records into a Polars DataFrame."""

    rows = []

    for event in events:
        rows.append({
            "event_id": event.get("event_id"),
            "user_id": event.get("user_id"),
            "source": event.get("source"),
            "event_type": event.get("event_type"),
            "timestamp": event.get("timestamp"),
            "project_id": event.get("project_id"),
        })

    return pl.DataFrame(rows)


def export_csv(dataframe, filename):
    """Export one analytics DataFrame to CSV."""

    output_path = OUTPUT_DIR / filename

    dataframe.write_csv(output_path)

    print(f"Exported: {output_path.name}")
    print(f"Rows: {dataframe.height}")


def main():

    print("=" * 60)
    print("COGNISTREAM - ANALYTICS CSV EXPORT")
    print("=" * 60)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load events
    events = load_events()

    print(f"\nTotal events loaded: {len(events)}")

    # 2. Create DataFrame
    df = create_dataframe(events)

    print(f"DataFrame rows: {df.height}")
    print(f"DataFrame columns: {df.width}")

    # 3. Source-wise summary
    source_summary = (
        df.group_by("source")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("source")
    )

    export_csv(
        source_summary,
        "source_summary.csv"
    )

    # 4. Developer-wise summary
    developer_summary = (
        df.group_by("user_id")
        .agg(
            pl.len().alias("total_events"),
            pl.col("source").n_unique().alias("sources_used"),
        )
        .sort("total_events", descending=True)
    )

    export_csv(
        developer_summary,
        "developer_summary.csv"
    )

    # 5. Event-type summary
    event_type_summary = (
        df.group_by("event_type")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("total_events", descending=True)
    )

    export_csv(
        event_type_summary,
        "event_type_summary.csv"
    )

    # 6. Daily activity summary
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

    export_csv(
        daily_summary,
        "daily_activity_summary.csv"
    )

    # 7. Project-wise summary
    project_summary = (
        df.group_by("project_id")
        .agg(
            pl.len().alias("total_events"),
            pl.col("user_id").n_unique().alias("active_developers"),
        )
        .sort("total_events", descending=True)
    )

    export_csv(
        project_summary,
        "project_summary.csv"
    )

    # 8. Export manifest
    manifest = {
        "total_events_processed": df.height,
        "unique_developers": df["user_id"].n_unique(),
        "unique_sources": df["source"].n_unique(),
        "unique_event_types": df["event_type"].n_unique(),
        "unique_projects": df["project_id"].n_unique(),
        "exported_files": [
            "source_summary.csv",
            "developer_summary.csv",
            "event_type_summary.csv",
            "daily_activity_summary.csv",
            "project_summary.csv",
        ],
    }

    manifest_path = OUTPUT_DIR / "export_manifest.json"

    with manifest_path.open("w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)

    print("\nExport manifest created.")

    print("\n" + "=" * 60)
    print("ALL ANALYTICS CSV EXPORTS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
