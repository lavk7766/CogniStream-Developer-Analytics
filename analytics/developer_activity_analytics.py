import polars as pl

from transformations.event_transformer import (
    fetch_raw_events,
    extract_event_fields,
    clean_events
)


# Calculate overall project metrics
def calculate_overview(events):

    coding_events = events.filter(
        pl.col("event_type") == "coding_session"
    )

    total_coding_seconds = (
        coding_events["duration_seconds"].sum() or 0
    )

    overview = {
        "total_events": events.height,
        "total_developers": events["user_id"].n_unique(),
        "total_sources": events["source"].n_unique(),
        "total_projects": (
            events["project_id"].drop_nulls().n_unique()
        ),
        "total_coding_sessions": coding_events.height,
        "total_coding_minutes": round(
            total_coding_seconds / 60, 2
        )
    }

    return overview


# Calculate activities by developer
def activities_by_developer(events):

    return (
        events
        .group_by("user_id")
        .agg([
            pl.len().alias("total_activities"),

            pl.col("source")
            .n_unique()
            .alias("active_sources")
        ])
        .sort("user_id")
    )


# Calculate activities by source
def activities_by_source(events):

    return (
        events
        .group_by("source")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("source")
    )


# Calculate activities by event type
def activities_by_event_type(events):

    return (
        events
        .group_by("event_type")
        .agg(
            pl.len().alias("total_events")
        )
        .sort("event_type")
    )


# Calculate coding duration by developer
def coding_duration_by_developer(events):

    return (
        events
        .filter(
            (pl.col("event_type") == "coding_session") &
            pl.col("duration_seconds").is_not_null()
        )
        .group_by("user_id")
        .agg([
            pl.len().alias("coding_sessions"),

            pl.col("duration_seconds")
            .cast(pl.UInt64)
            .sum()
            .alias("total_coding_seconds")
        ])
        .with_columns(
            (pl.col("total_coding_seconds") / 60)
            .round(2)
            .alias("total_coding_minutes")
        )
        .sort("user_id")
    )


# Main analytics execution
def main():

    raw_events = fetch_raw_events()

    structured_events = extract_event_fields(
        raw_events
    )

    cleaned_events, statistics = clean_events(
        structured_events
    )

    print("=" * 60)
    print("COGNISTREAM - DEVELOPER ACTIVITY ANALYTICS")
    print("=" * 60)

    print("\n1. Data Quality Summary")

    for key, value in statistics.items():
        print(f"{key}: {value}")

    print("\n2. Overall Developer Activity Metrics")

    overview = calculate_overview(cleaned_events)

    for key, value in overview.items():
        print(f"{key}: {value}")

    print("\n3. Activities by Developer")
    print(activities_by_developer(cleaned_events))

    print("\n4. Activities by Source")
    print(activities_by_source(cleaned_events))

    print("\n5. Activities by Event Type")
    print(activities_by_event_type(cleaned_events))

    print("\n6. Coding Duration by Developer")
    print(coding_duration_by_developer(cleaned_events))

    print("\nAnalytics execution completed successfully.")


if __name__ == "__main__":
    main()