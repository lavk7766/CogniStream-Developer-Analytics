-- CogniStream: Schema and Ingestion Compatibility Validation
-- Date: 19 December 2026
-- Author: Manash Mandal
-- All queries are read-only.

-- 1. ClickHouse version
SELECT version();

-- 2. Available tables
SHOW TABLES FROM cognistream;

-- 3. Raw table definition
SHOW CREATE TABLE cognistream.raw_events;

-- 4. Processed table definition
SHOW CREATE TABLE cognistream.processed_events;

-- 5. Raw data count and checksum
SELECT
    count() AS raw_count,
    sum(cityHash64(*)) AS data_checksum
FROM cognistream.raw_events;

-- 6. Processed data count and checksum
SELECT
    count() AS processed_count,
    sum(cityHash64(*)) AS data_checksum
FROM cognistream.processed_events;

-- 7. Raw event source coverage
SELECT
    source,
    count() AS total_records
FROM cognistream.raw_events
GROUP BY source
ORDER BY source;

-- 8. JSON validity
SELECT count() AS invalid_json_records
FROM cognistream.raw_events
WHERE NOT isValidJSON(raw_payload);

-- 9. Incoming event field extraction
SELECT
    source,
    JSONExtractString(raw_payload, 'event_id') AS event_id,
    JSONExtractString(raw_payload, 'user_id') AS user_id,
    JSONExtractString(raw_payload, 'project_id') AS project_id,
    JSONExtractString(raw_payload, 'event_type') AS event_type,
    JSONExtractString(raw_payload, 'timestamp') AS event_timestamp
FROM cognistream.raw_events
ORDER BY event_id;

-- 10. UTC timestamp conversion
SELECT
    source,
    JSONExtractString(raw_payload, 'timestamp') AS original_timestamp,
    parseDateTime64BestEffortOrNull(
        JSONExtractString(raw_payload, 'timestamp'),
        3,
        'UTC'
    ) AS parsed_timestamp
FROM cognistream.raw_events
ORDER BY source;

-- 11. Optional duration validation
SELECT
    source,
    JSONExtractString(raw_payload, 'event_id') AS event_id,
    JSONExtract(
        raw_payload,
        'duration_seconds',
        'Nullable(UInt32)'
    ) AS duration_seconds
FROM cognistream.raw_events
ORDER BY event_id;