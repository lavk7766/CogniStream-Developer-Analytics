
import pandas as pd

DEFAULT_SESSION_GAP_MINUTES = 30


def prepare_events(events):
    """Convert events into a consistently sorted DataFrame."""
    if hasattr(events, "to_pandas"):
        events = events.to_pandas()
    else:
        events = pd.DataFrame(events).copy()

    if events.empty:
        return events

    events["event_timestamp"] = pd.to_datetime(
        events["event_timestamp"],
        utc=True,
        errors="coerce",
    )

    events = events.dropna(
        subset=["user_id", "event_timestamp"]
    ).sort_values(
        ["user_id", "event_timestamp"]
    ).reset_index(drop=True)

    return events


def calculate_sessions(
    events,
    gap_minutes=DEFAULT_SESSION_GAP_MINUTES,
):
    """
    Group events into developer sessions.

    A new session starts when the gap between consecutive
    events exceeds the configured threshold.

    Elapsed span is not actual working duration.
    """
    events = prepare_events(events)

    columns = [
        "user_id",
        "session_number",
        "start_time",
        "end_time",
        "elapsed_span_minutes",
        "event_count",
        "recorded_duration_seconds",
    ]

    if events.empty:
        return pd.DataFrame(columns=columns)

    events["gap_minutes"] = (
        events.groupby("user_id")["event_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    events["new_session"] = (
        events["gap_minutes"].isna()
        | (events["gap_minutes"] > gap_minutes)
    )

    events["session_number"] = (
        events.groupby("user_id")["new_session"].cumsum()
    )

    if "duration_seconds" in events.columns:
        events["duration_seconds"] = pd.to_numeric(
            events["duration_seconds"],
            errors="coerce",
        )
    else:
        events["duration_seconds"] = float("nan")

    sessions = (
        events.groupby(["user_id", "session_number"])
        .agg(
            start_time=("event_timestamp", "min"),
            end_time=("event_timestamp", "max"),
            event_count=("event_id", "count"),
            recorded_duration_seconds=(
                "duration_seconds",
                lambda values: values.sum(min_count=1),
            ),
        )
        .reset_index()
    )

    sessions["elapsed_span_minutes"] = (
        sessions["end_time"] - sessions["start_time"]
    ).dt.total_seconds() / 60

    return sessions[columns]


def calculate_interruption_proxies(
    events,
    gap_minutes=DEFAULT_SESSION_GAP_MINUTES,
):
    """
    Identify inactivity gaps exceeding the configured threshold.

    These gaps are proxies, not confirmed interruptions.
    """
    events = prepare_events(events)

    columns = [
        "user_id",
        "event_timestamp",
        "gap_minutes",
    ]

    if events.empty:
        return pd.DataFrame(columns=columns)

    events["gap_minutes"] = (
        events.groupby("user_id")["event_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    return events.loc[
        events["gap_minutes"] > gap_minutes,
        columns,
    ].reset_index(drop=True)


def calculate_task_switches(events):
    """
    Identify project and source transitions between
    consecutive events belonging to the same developer.

    Transitions are proxies, not confirmed task switches.
    """
    events = prepare_events(events)

    columns = [
        "user_id",
        "event_timestamp",
        "previous_project",
        "project_id",
        "project_switch",
        "previous_source",
        "source",
        "source_switch",
    ]

    if events.empty:
        return pd.DataFrame(columns=columns)

    events["previous_project"] = (
        events.groupby("user_id")["project_id"].shift(1)
    )

    events["previous_source"] = (
        events.groupby("user_id")["source"].shift(1)
    )

    events["project_switch"] = (
        events["project_id"].notna()
        & events["previous_project"].notna()
        & (
            events["project_id"]
            != events["previous_project"]
        )
    )

    events["source_switch"] = (
        events["source"].notna()
        & events["previous_source"].notna()
        & (
            events["source"]
            != events["previous_source"]
        )
    )

    return events[columns].reset_index(drop=True)


def calculate_context_switches(
    events,
    gap_minutes=DEFAULT_SESSION_GAP_MINUTES,
):
    """
    Detect context changes within the same developer session.

    Context dimensions:
    - Project
    - Source
    - Event type

    Transitions across separate sessions are excluded.
    """
    events = prepare_events(events)

    columns = [
        "user_id",
        "event_timestamp",
        "session_number",
        "previous_project",
        "project_id",
        "project_switch",
        "previous_source",
        "source",
        "source_switch",
        "previous_event_type",
        "event_type",
        "event_type_switch",
        "context_switch",
    ]

    if events.empty:
        return pd.DataFrame(columns=columns)

    events["gap_minutes"] = (
        events.groupby("user_id")["event_timestamp"]
        .diff()
        .dt.total_seconds()
        .div(60)
    )

    events["new_session"] = (
        events["gap_minutes"].isna()
        | (events["gap_minutes"] > gap_minutes)
    )

    events["session_number"] = (
        events.groupby("user_id")["new_session"].cumsum()
    )

    group_columns = ["user_id", "session_number"]

    events["previous_project"] = (
        events.groupby(group_columns)["project_id"].shift(1)
    )

    events["previous_source"] = (
        events.groupby(group_columns)["source"].shift(1)
    )

    events["previous_event_type"] = (
        events.groupby(group_columns)["event_type"].shift(1)
    )

    events["project_switch"] = (
        events["project_id"].notna()
        & events["previous_project"].notna()
        & (events["project_id"] != events["previous_project"])
    )

    events["source_switch"] = (
        events["source"].notna()
        & events["previous_source"].notna()
        & (events["source"] != events["previous_source"])
    )

    events["event_type_switch"] = (
        events["event_type"].notna()
        & events["previous_event_type"].notna()
        & (events["event_type"] != events["previous_event_type"])
    )

    events["context_switch"] = (
        events["project_switch"]
        | events["source_switch"]
        | events["event_type_switch"]
    )

    return events[columns].reset_index(drop=True)


def calculate_session_gaps(sessions):
    """
    Calculate the time between consecutive sessions
    belonging to the same developer.
    """
    columns = [
        "user_id",
        "previous_session_number",
        "session_number",
        "previous_end_time",
        "start_time",
        "gap_minutes",
    ]

    if sessions.empty:
        return pd.DataFrame(columns=columns)

    ordered = sessions.sort_values(
        ["user_id", "start_time"]
    ).copy()

    ordered["previous_session_number"] = (
        ordered.groupby("user_id")["session_number"].shift(1)
    )

    ordered["previous_end_time"] = (
        ordered.groupby("user_id")["end_time"].shift(1)
    )

    ordered["gap_minutes"] = (
        ordered["start_time"] - ordered["previous_end_time"]
    ).dt.total_seconds() / 60

    gaps = ordered.dropna(
        subset=["previous_end_time"]
    )

    return gaps[columns].reset_index(drop=True)


def calculate_developer_session_summary(
    sessions,
    session_gaps=None,
    context_switches=None,
):
    """
    Calculate supporting session aggregates per developer.
    """
    columns = [
        "user_id",
        "total_sessions",
        "total_events",
        "average_session_span_minutes",
        "longest_session_span_minutes",
        "recorded_duration_seconds",
        "average_session_gap_minutes",
        "context_switches",
    ]

    if sessions.empty:
        return pd.DataFrame(columns=columns)

    summary = (
        sessions.groupby("user_id")
        .agg(
            total_sessions=("session_number", "count"),
            total_events=("event_count", "sum"),
            average_session_span_minutes=(
                "elapsed_span_minutes", "mean"
            ),
            longest_session_span_minutes=(
                "elapsed_span_minutes", "max"
            ),
            recorded_duration_seconds=(
                "recorded_duration_seconds",
                lambda values: values.sum(min_count=1),
            ),
        )
        .reset_index()
    )

    if session_gaps is not None and not session_gaps.empty:
        gap_summary = (
            session_gaps.groupby("user_id")["gap_minutes"]
            .mean()
            .rename("average_session_gap_minutes")
            .reset_index()
        )

        summary = summary.merge(
            gap_summary,
            on="user_id",
            how="left",
        )
    else:
        summary["average_session_gap_minutes"] = float("nan")

    if context_switches is not None and not context_switches.empty:
        switch_summary = (
            context_switches.groupby("user_id")["context_switch"]
            .sum()
            .rename("context_switches")
            .reset_index()
        )

        summary = summary.merge(
            switch_summary,
            on="user_id",
            how="left",
        )
    else:
        summary["context_switches"] = 0

    summary["context_switches"] = (
        summary["context_switches"].fillna(0).astype(int)
    )

    return summary[columns].sort_values(
        "user_id"
    ).reset_index(drop=True)
