
import streamlit as st

from transformations.event_transformer import (
    fetch_raw_events,
    extract_event_fields,
    clean_events,
)


@st.cache_data(ttl=60)
def load_dashboard_data():
    """
    Fetch events from ClickHouse, extract structured fields,
    and apply the existing project data-cleaning pipeline.
    """
    raw_events = fetch_raw_events()

    if raw_events.is_empty():
        return raw_events.to_pandas(), {}

    structured_events = extract_event_fields(raw_events)
    cleaned_events, quality_stats = clean_events(structured_events)

    return cleaned_events.to_pandas(), quality_stats