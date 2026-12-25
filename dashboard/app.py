import streamlit as st
import pandas as pd
import plotly.express as px

from dashboard.data import load_dashboard_data
from dashboard.metrics import (
    prepare_events,
    calculate_sessions,
    calculate_interruption_proxies,
    calculate_task_switches,
)

st.set_page_config(
    page_title="CogniStream Developer Analytics",
    page_icon="📊",
    layout="wide",
)

st.title("CogniStream")
st.subheader("Developer Activity Analytics")
st.caption("Developer activity, sessions, duration and collaboration insights")

# --------------------------------------------------
# Load data
# --------------------------------------------------

try:
    df, quality_stats = load_dashboard_data()
except Exception as exc:
    st.error(f"Unable to load dashboard data: {exc}")
    st.stop()

if df.empty:
    st.warning("No event records are currently available.")
    st.stop()

df = prepare_events(df)

required_columns = {
    "event_id", "user_id", "project_id",
    "source", "event_type", "event_timestamp"
}

missing = required_columns - set(df.columns)

if missing:
    st.error(f"Missing required columns: {sorted(missing)}")
    st.stop()

# --------------------------------------------------
# Sidebar filters
# --------------------------------------------------

st.sidebar.title("Dashboard Filters")

users = sorted(df["user_id"].dropna().astype(str).unique())
sources = sorted(df["source"].dropna().astype(str).unique())
projects = sorted(df["project_id"].dropna().astype(str).unique())

selected_users = st.sidebar.multiselect(
    "Developers",
    users,
    default=users,
)

selected_sources = st.sidebar.multiselect(
    "Activity Sources",
    sources,
    default=sources,
)

selected_projects = st.sidebar.multiselect(
    "Projects",
    projects,
    default=projects,
)

gap_minutes = st.sidebar.slider(
    "Session / inactivity threshold (minutes)",
    min_value=5,
    max_value=120,
    value=30,
    step=5,
)

start_date = df["event_timestamp"].min().date()
end_date = df["event_timestamp"].max().date()

date_range = st.sidebar.date_input(
    "Date range",
    value=(start_date, end_date),
    min_value=start_date,
    max_value=end_date,
)


# --------------------------------------------------
# Apply filters
# --------------------------------------------------

# First filter only by developer and date.
# Keep all sources and projects for accurate time-based analytics.
analysis_events = df.copy()

if selected_users:
    analysis_events = analysis_events[
        analysis_events["user_id"].astype(str).isin(selected_users)
    ]
else:
    analysis_events = analysis_events.iloc[0:0]

if len(date_range) == 2:
    from_date, to_date = date_range

    analysis_events = analysis_events[
        (analysis_events["event_timestamp"].dt.date >= from_date)
        & (analysis_events["event_timestamp"].dt.date <= to_date)
    ]

analysis_events = prepare_events(analysis_events)

# Apply source and project filters for event-level dashboard displays.
filtered = analysis_events.copy()

if selected_sources:
    filtered = filtered[
        filtered["source"].astype(str).isin(selected_sources)
    ]
else:
    filtered = filtered.iloc[0:0]

if selected_projects:
    filtered = filtered[
        filtered["project_id"].astype(str).isin(selected_projects)
    ]
else:
    filtered = filtered.iloc[0:0]

if analysis_events.empty:
    st.warning("No events match the selected developer and date filters.")
    st.stop()

if filtered.empty:
    st.warning("No events match the selected source and project filters.")
    st.stop()

# --------------------------------------------------
# Calculate analytics
# --------------------------------------------------

# Time-based metrics use the complete developer/date event sequence.
sessions = calculate_sessions(
    analysis_events,
    gap_minutes=gap_minutes,
)

interruptions = calculate_interruption_proxies(
    analysis_events,
    gap_minutes=gap_minutes,
)

switches = calculate_task_switches(analysis_events)

# Event-level metrics use all selected filters.
total_events = len(filtered)
total_developers = filtered["user_id"].nunique()
total_projects = filtered["project_id"].nunique()
total_sessions = len(sessions)

project_switch_count = (
    int(switches["project_switch"].sum())
    if not switches.empty else 0
)

source_switch_count = (
    int(switches["source_switch"].sum())
    if not switches.empty else 0
)

duration_values = pd.to_numeric(
    filtered["duration_seconds"],
    errors="coerce",
) if "duration_seconds" in filtered.columns else pd.Series(
    dtype="float64"
)

recorded_count = int(duration_values.notna().sum())
missing_count = total_events - recorded_count

recorded_duration = duration_values.sum(min_count=1)


# --------------------------------------------------
# Navigation
# --------------------------------------------------

page = st.sidebar.radio(
    "Dashboard Sections",
    [
        "Overview",
        "Developer Activity",
        "Session Analysis",
        "Activity Duration",
        "Interruption Analysis",
        "Task Switching",
        "Data Quality",
    ],
)

# --------------------------------------------------
# Overview
# --------------------------------------------------

if page == "Overview":

    st.header("Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Events", total_events)
    c2.metric("Developers", total_developers)
    c3.metric("Projects", total_projects)
    c4.metric("Sessions", total_sessions)

    c5, c6, c7, c8 = st.columns(4)

    c5.metric("Inactivity Gaps", len(interruptions))
    c6.metric("Project Switches", project_switch_count)
    c7.metric("Source Switches", source_switch_count)
    c8.metric("Recorded Durations", recorded_count)

    st.divider()

    st.subheader("Event Activity Over Time")

    daily = (
        filtered.assign(
            activity_date=filtered["event_timestamp"].dt.date
        )
        .groupby("activity_date")
        .size()
        .reset_index(name="event_count")
    )

    if not daily.empty:
        fig = px.line(
            daily,
            x="activity_date",
            y="event_count",
            markers=True,
            title="Daily Developer Events",
        )
        st.plotly_chart(fig, width="stretch")

    col1, col2 = st.columns(2)

    with col1:
        source_counts = (
            filtered.groupby("source")
            .size()
            .reset_index(name="events")
        )

        fig = px.bar(
            source_counts,
            x="source",
            y="events",
            title="Events by Source",
        )
        st.plotly_chart(fig, width="stretch")

    with col2:
        type_counts = (
            filtered.groupby("event_type")
            .size()
            .reset_index(name="events")
        )

        fig = px.pie(
            type_counts,
            names="event_type",
            values="events",
            title="Event Type Distribution",
        )
        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# Developer Activity
# --------------------------------------------------

elif page == "Developer Activity":

    st.header("Developer Activity")

    activity = (
        filtered.groupby("user_id")
        .size()
        .reset_index(name="event_count")
        .sort_values("event_count", ascending=False)
    )

    fig = px.bar(
        activity,
        x="user_id",
        y="event_count",
        title="Events by Developer",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Activity by Event Type")

    event_activity = (
        filtered.groupby(["user_id", "event_type"])
        .size()
        .reset_index(name="event_count")
    )

    fig = px.bar(
        event_activity,
        x="user_id",
        y="event_count",
        color="event_type",
        barmode="stack",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(activity, use_container_width=True)

# --------------------------------------------------
# Session Analysis
# --------------------------------------------------

elif page == "Session Analysis":

    st.header("Developer Activity Sessions")

    st.caption(
        f"A new session starts when consecutive events "
        f"are separated by more than {gap_minutes} minutes."
    )

    st.metric("Total Sessions", total_sessions)

    if not sessions.empty:

        st.subheader("Session Summary")

        st.dataframe(
            sessions,
            use_container_width=True,
            hide_index=True,
        )

        fig = px.bar(
            sessions,
            x="user_id",
            y="event_count",
            color="session_number",
            title="Events per Developer Session",
        )

        st.plotly_chart(fig, use_container_width=True)

        fig = px.scatter(
            sessions,
            x="start_time",
            y="elapsed_span_minutes",
            color="user_id",
            size="event_count",
            hover_data=["end_time"],
            title="Session Elapsed Spans",
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No sessions found.")

    st.info(
        "Elapsed session span = end time minus start time. "
        "It is not actual working duration."
    )

# --------------------------------------------------
# Activity Duration
# --------------------------------------------------

elif page == "Activity Duration":

    st.header("Activity Duration Analysis")

    col1, col2 = st.columns(2)

    col1.metric(
        "Events with Recorded Duration",
        recorded_count,
    )

    col2.metric(
        "Events Without Recorded Duration",
        missing_count,
    )

    if recorded_count:
        st.metric(
            "Sum of Recorded Event Durations (seconds)",
            f"{recorded_duration:,.2f}",
        )
    else:
        st.warning("No recorded duration values are available.")

    st.subheader("Duration Data Coverage")

    coverage = pd.DataFrame({
        "Duration Status": [
            "Recorded",
            "Missing",
        ],
        "Events": [
            recorded_count,
            missing_count,
        ],
    })

    fig = px.pie(
        coverage,
        names="Duration Status",
        values="Events",
        title="Recorded vs Missing Duration",
    )

    st.plotly_chart(fig, use_container_width=True)

    st.warning(
        "Duration values are available for only "
        f"{recorded_count} of {total_events} filtered events. "
        "The recorded sum is partial and must not be interpreted "
        "as total actual working time."
    )

    st.markdown(
        """
        **Metric definitions**

        - Recorded event duration: value from `duration_seconds`.
        - Elapsed session span: difference between session end and start.
        - Missing duration: no recorded duration value.
        - Estimated elapsed span is not actual working time.
        """
    )

# --------------------------------------------------
# Interruption Analysis
# --------------------------------------------------

elif page == "Interruption Analysis":

    st.header("Interruption Proxy Analysis")

    st.metric(
        "Long Inactivity Gaps",
        len(interruptions),
    )

    st.caption(
        f"Definition: time between consecutive events "
        f"for the same developer greater than {gap_minutes} minutes."
    )

    st.warning(
        "These gaps are inactivity proxies. They do not prove "
        "that a developer was interrupted or stopped working."
    )

    if not interruptions.empty:

        fig = px.bar(
            interruptions,
            x="event_timestamp",
            y="gap_minutes",
            color="user_id",
            title="Long Inactivity Gaps",
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            interruptions,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No long inactivity gaps detected.")

# --------------------------------------------------
# Task Switching
# --------------------------------------------------

elif page == "Task Switching":

    st.header("Task-Switch Proxy Analysis")

    st.caption(
        "A project or source transition between consecutive "
        "events for the same developer."
    )

    c1, c2 = st.columns(2)

    c1.metric("Project Transitions", project_switch_count)
    c2.metric("Source Transitions", source_switch_count)

    st.warning(
        "These are transition proxies, not confirmed task switches. "
        "A source transition does not necessarily mean a change "
        "in the developer's actual task."
    )

    if not switches.empty:

        project_events = switches[
            switches["project_switch"]
        ]

        source_events = switches[
            switches["source_switch"]
        ]

        st.subheader("Project Transitions")
        st.dataframe(
            project_events,
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Source Transitions")
        st.dataframe(
            source_events,
            use_container_width=True,
            hide_index=True,
        )

# --------------------------------------------------
# Data Quality
# --------------------------------------------------

elif page == "Data Quality":

    st.header("Data Quality Report")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Original Records",
        quality_stats.get("original_records", 0),
    )

    c2.metric(
        "Valid Records",
        quality_stats.get("valid_records", 0),
    )

    c3.metric(
        "Invalid Records Removed",
        quality_stats.get("invalid_records_removed", 0),
    )

    c4.metric(
        "Duplicates Removed",
        quality_stats.get("duplicate_records_removed", 0),
    )

    st.subheader("Data Schema")

    schema = pd.DataFrame({
        "Column": filtered.columns,
        "Data Type": filtered.dtypes.astype(str).values,
        "Missing Values": filtered.isna().sum().values,
    })

    st.dataframe(
        schema,
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Sample Events")

    st.dataframe(
        filtered.head(20),
        use_container_width=True,
        hide_index=True,
    )

# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "CogniStream Developer Analytics | "
    "Powered by ClickHouse, Polars, Pandas and Streamlit"
)
