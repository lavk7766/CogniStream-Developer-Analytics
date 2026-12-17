-- CogniStream: Database Validation Queries
-- Validated on: 17 December 2026

-- 1. Server version
SELECT version();

-- 2. Database availability
SHOW DATABASES;

-- 3. Connected user
SELECT currentUser();

-- 4. Connection test
SELECT 1 AS connection_test;

-- 5. Verify tables
SHOW TABLES FROM cognistream;

-- 6. Verify raw table structure
DESCRIBE TABLE cognistream.raw_events;

-- 7. Verify processed table structure
DESCRIBE TABLE cognistream.processed_events;

-- 8. Raw record count
SELECT count() AS total_raw_records
FROM cognistream.raw_events;

-- 9. Processed record count
SELECT count() AS total_processed_records
FROM cognistream.processed_events;

-- 10. Activities by source
SELECT
    source,
    count() AS total_events
FROM cognistream.processed_events
GROUP BY source
ORDER BY source;

-- 11. Activities by developer
SELECT
    user_id,
    count() AS total_activities
FROM cognistream.processed_events
GROUP BY user_id
ORDER BY user_id;

-- 12. Coding duration in minutes
SELECT
    user_id,
    sum(duration_seconds) / 60 AS coding_minutes
FROM cognistream.processed_events
WHERE event_type = 'coding_session'
GROUP BY user_id;

-- 13. Duplicate event detection
SELECT
    source,
    event_id,
    count() AS duplicate_count
FROM cognistream.processed_events
GROUP BY source, event_id
HAVING count() > 1;

-- 14. Missing or empty required field validation
SELECT count() AS invalid_records
FROM cognistream.processed_events
WHERE
    trimBoth(event_id) = ''
    OR trimBoth(user_id) = ''
    OR trimBoth(source) = ''
    OR trimBoth(event_type) = '';

-- 15. Raw JSON validation
SELECT count() AS invalid_json_records
FROM cognistream.raw_events
WHERE NOT isValidJSON(raw_payload);