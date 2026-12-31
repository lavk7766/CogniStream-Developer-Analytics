
-- ============================================================
-- CogniStream Developer Analytics
-- Day 15: Analytical ClickHouse SQL Queries
-- ============================================================

USE cognistream;

-- 1. DAILY DEVELOPER ACTIVITY
-- Shows daily event count and active developers.

SELECT
    toDate(event_timestamp) AS activity_date,
    count() AS total_events,
    uniqExact(user_id) AS active_developers
FROM processed_events
GROUP BY activity_date
ORDER BY activity_date;


-- 2. SOURCE MIX SUMMARY
-- Normalize source names to avoid GitHub/github duplication.

SELECT
    lowerUTF8(source) AS normalized_source,
    count() AS total_events,
    round(
        count() * 100.0 / sum(count()) OVER (),
        2
    ) AS percentage
FROM processed_events
GROUP BY normalized_source
ORDER BY total_events DESC;


-- 3. DEVELOPER SESSION SUMMARY
-- A new session starts when the gap is greater than 30 minutes.
-- Session span is last event timestamp minus first event timestamp.

WITH ordered_events AS
(
    SELECT
        user_id,
        event_timestamp,
        event_id,
        lagInFrame(event_timestamp, 1, event_timestamp) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_timestamp
    FROM processed_events
),
session_boundaries AS
(
    SELECT
        *,
        if(
            dateDiff('second', previous_timestamp, event_timestamp) > 1800,
            1,
            0
        ) AS new_session
    FROM ordered_events
),
session_ids AS
(
    SELECT
        *,
        sum(new_session) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS session_id
    FROM session_boundaries
)
SELECT
    user_id,
    session_id,
    min(event_timestamp) AS session_start,
    max(event_timestamp) AS session_end,
    count() AS events_in_session,
    dateDiff(
        'second',
        min(event_timestamp),
        max(event_timestamp)
    ) AS session_span_seconds
FROM session_ids
GROUP BY user_id, session_id
ORDER BY user_id, session_start;


-- 4. CONTEXT-SWITCHING SUMMARY
-- A context switch occurs when project, source, or event type
-- changes between consecutive events within the same session.
-- First event of each session is not counted as a switch.

WITH ordered_events AS
(
    SELECT
        user_id,
        event_timestamp,
        event_id,
        project_id,
        lowerUTF8(source) AS normalized_source,
        event_type,

        lagInFrame(event_timestamp, 1, event_timestamp) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_timestamp,

        lagInFrame(project_id, 1, project_id) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_project,

        lagInFrame(lowerUTF8(source), 1, lowerUTF8(source)) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_source,

        lagInFrame(event_type, 1, event_type) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS previous_event_type

    FROM processed_events
),
session_boundaries AS
(
    SELECT
        *,
        if(
            dateDiff('second', previous_timestamp, event_timestamp) > 1800,
            1,
            0
        ) AS new_session
    FROM ordered_events
),
session_ids AS
(
    SELECT
        *,
        sum(new_session) OVER
        (
            PARTITION BY user_id
            ORDER BY event_timestamp, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS session_id
    FROM session_boundaries
),
switch_flags AS
(
    SELECT
        *,
        if(
            new_session = 0
            AND
            (
                project_id != previous_project
                OR normalized_source != previous_source
                OR event_type != previous_event_type
            ),
            1,
            0
        ) AS context_switch
    FROM session_ids
)
SELECT
    user_id,
    countIf(context_switch = 1) AS total_context_switches,
    count() AS total_events,
    round(
        countIf(context_switch = 1) * 1.0 / count(),
        3
    ) AS context_switch_ratio
FROM switch_flags
GROUP BY user_id
ORDER BY total_context_switches DESC;
