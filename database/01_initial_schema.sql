-- CogniStream: Initial ClickHouse Database Schema
-- Status: Locally implemented and validated
-- Validation date: 17 December 2026
-- Team schema approval pending

CREATE DATABASE IF NOT EXISTS cognistream;


-- ==========================================
-- 1. Raw Developer Activity Events
-- ==========================================

CREATE TABLE IF NOT EXISTS cognistream.raw_events
(
    raw_record_id UUID DEFAULT generateUUIDv4(),

    source LowCardinality(String),

    raw_payload String,

    ingested_at DateTime64(3, 'UTC')
        DEFAULT now64(3)
)
ENGINE = MergeTree()
ORDER BY (source, ingested_at, raw_record_id);


-- ==========================================
-- 2. Processed Developer Activity Events
-- ==========================================

CREATE TABLE IF NOT EXISTS cognistream.processed_events
(
    event_id String,

    user_id String,

    project_id Nullable(String),

    source LowCardinality(String),

    event_type LowCardinality(String),

    event_timestamp DateTime64(3, 'UTC'),

    duration_seconds Nullable(UInt32),

    metadata String DEFAULT '{}',

    ingested_at DateTime64(3, 'UTC')
        DEFAULT now64(3)
)
ENGINE = MergeTree()
ORDER BY (user_id, event_timestamp, source, event_id);