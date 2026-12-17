-- CogniStream: Initial Sample Developer Activity Data
-- Data type: Synthetic test records
-- Event date: 16 December 2026
-- Validated on: 17 December 2026
-- Execute only once on an empty test database.

-- ==========================================
-- 1. Insert Raw Developer Activity Events
-- ==========================================

INSERT INTO cognistream.raw_events
(source, raw_payload)
VALUES
(
    'GitHub',
    '{"event_id":"E001","user_id":"DEV01","project_id":"PRJ01","event_type":"commit","timestamp":"2026-12-16T09:00:00Z"}'
),
(
    'Slack',
    '{"event_id":"E002","user_id":"DEV01","project_id":"PRJ01","event_type":"message_sent","timestamp":"2026-12-16T09:30:00Z"}'
),
(
    'Jira',
    '{"event_id":"E003","user_id":"DEV02","project_id":"PRJ01","event_type":"issue_updated","timestamp":"2026-12-16T10:00:00Z"}'
),
(
    'VSCode',
    '{"event_id":"E004","user_id":"DEV02","project_id":"PRJ01","event_type":"coding_session","timestamp":"2026-12-16T10:30:00Z","duration_seconds":5400}'
);


-- ==========================================
-- 2. Insert Processed Developer Activity Events
-- ==========================================

INSERT INTO cognistream.processed_events
(
    event_id,
    user_id,
    project_id,
    source,
    event_type,
    event_timestamp,
    duration_seconds
)
VALUES
(
    'E001', 'DEV01', 'PRJ01', 'GitHub',
    'commit', '2026-12-16 09:00:00', NULL
),
(
    'E002', 'DEV01', 'PRJ01', 'Slack',
    'message_sent', '2026-12-16 09:30:00', NULL
),
(
    'E003', 'DEV02', 'PRJ01', 'Jira',
    'issue_updated', '2026-12-16 10:00:00', NULL
),
(
    'E004', 'DEV02', 'PRJ01', 'VSCode',
    'coding_session', '2026-12-16 10:30:00', 5400
);