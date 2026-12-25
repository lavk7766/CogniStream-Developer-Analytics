# CogniStream — Feature Engineering Specification

**Project:** CogniStream Developer Analytics  
**Prepared by:** Lav Kumar  
**Assignment date:** 22 December 2026  
**Retrospective completion date:** 25 December 2026  
**Status:** Proposed — Pending Team Review and Approval

## 1. Purpose

Define practical developer-activity features that can be derived from the current normalized ActivityEvent data.

This specification covers:

1. Activity sessions.
2. Activity-duration measures.
3. Interruption proxies.
4. Task-switch proxies.
5. Source-column mapping.
6. Assumptions, limitations, and implementation requirements.

The purpose is to describe observable event activity. These metrics must not be interpreted as direct measurements of productivity, attention, effort, or mental state.

## 2. Verified Input Schema

The current common ActivityEvent structure documented in `docs/event_naming_conventions.md` contains:

| Field | Type | Required | Feature-engineering use |
|---|---|---:|---|
| event_id | String | Yes | Unique event reference and duplicate checks |
| user_id | String | Yes | Developer grouping |
| source | Source enum/string | Yes | Identify event origin |
| event_type | String | Yes | Categorize observed activity |
| timestamp | Timezone-aware datetime | Yes | Ordering, time gaps, and session boundaries |
| project_id | String | Yes | Project grouping and project-switch proxy |
| metadata | Dictionary | Yes in serialized events | Additional source-specific context, when present |

### Important schema limitation

`duration_seconds` is not currently part of the ActivityEvent model. ClickHouse has a nullable duration field, but the documented ingestion mapping does not currently populate it.

Therefore, elapsed time between events must not be represented as verified activity duration.

## 3. Feature Definitions

### 3.1 Activity Sessions

**Definition:** A session is a sequence of events from the same developer and project, separated by no more than a configurable inactivity threshold.

Proposed initial rule:

- Group events by `user_id` and `project_id`.
- Sort events by `timestamp` in ascending order.
- Start a new session when the gap between consecutive events is greater than 30 minutes.
- Start a new session when the project changes.
- Keep source changes within the same user/project session; record them separately as source transitions.
- Use UTC timestamps for all calculations.

| Feature | Definition |
|---|---|
| session_id | Generated identifier for a derived session |
| session_start | Timestamp of the first event |
| session_end | Timestamp of the last event |
| session_elapsed_seconds | Difference between last and first event timestamps |
| session_event_count | Number of events in the session |
| session_source_count | Number of distinct sources represented |
| session_project_id | Project associated with the session |
| session_active_days | Number of distinct UTC dates represented, if needed for reporting |

**Formula:**

`session_elapsed_seconds = session_end - session_start`

This measures elapsed time between observed events. It does not measure continuous work time.

**Example:** If the first event occurs at 09:00 and the last event occurs at 09:20, the session elapsed time is 1,200 seconds. This does not prove that the developer worked continuously for 20 minutes.

### 3.2 Activity-Duration Features

The current event schema does not provide an explicit activity duration.

Recommended measures:

| Feature | Calculation | Interpretation |
|---|---|---|
| observed_event_count | Count of valid events | Volume of recorded activity |
| session_elapsed_seconds | Last event timestamp minus first event timestamp | Observed session span |
| mean_inter_event_gap_seconds | Mean time difference between consecutive events in a session | Spacing between recorded events |
| median_inter_event_gap_seconds | Median time difference between consecutive events in a session | Typical spacing between recorded events |
| explicit_activity_duration_seconds | Use duration_seconds only when reliably supplied | Actual duration only when supported by the source |

**Do not calculate total active duration by summing inter-event gaps.** A developer may be working without generating an event, or may have stopped working while an application remains open.

If reliable start/end events or duration measurements become available, the team may add a validated duration calculation.

### 3.3 Interruption Proxies

**Definition:** An interruption proxy identifies a relatively long gap between consecutive recorded events within a derived session.

Proposed initial rule:

- A gap of 5 minutes or more and no more than 30 minutes is counted as a long inactivity gap.
- Gaps greater than 30 minutes start a new session and are not counted as within-session interruption proxies.
- Thresholds must be configurable and reviewed against actual event patterns.

| Feature | Calculation | Interpretation |
|---|---|---|
| long_gap_count | Count of consecutive event gaps from 5 to 30 minutes | Potential interruption or inactivity periods |
| longest_inter_event_gap_seconds | Maximum consecutive event gap within a session | Longest observed gap |
| mean_inter_event_gap_seconds | Mean consecutive event gap | Event spacing |
| interruption_proxy_rate | Long-gap count divided by event count, where event count is non-zero | Relative frequency of long gaps |

**Limitation:** A long gap does not prove an interruption. It may represent reading, thinking, meetings, offline work, or missing telemetry. These features must be labelled "inactivity-gap proxies", not confirmed interruptions.

### 3.4 Task-Switch Proxies

The current schema does not contain a dedicated `task_id` or verified task-start/task-end fields.

Consequently, task switching cannot be measured directly.

Use the following observable proxies:

| Feature | Calculation | Interpretation |
|---|---|---|
| project_switch_count | Count consecutive events for the same user where project_id changes | Project-context transition |
| source_switch_count | Count consecutive events for the same user where source changes | Tool/source transition |
| event_type_transition_count | Count changes in consecutive event_type values | Event-category transition |
| distinct_projects_per_session | Count distinct project_id values in a session | Project diversity |
| distinct_sources_per_session | Count distinct source values in a session | Tool diversity |

**Recommended primary proxy:** `project_switch_count`.

**Secondary proxy:** `source_switch_count`.

An event-type change alone must not be treated as a task switch. A developer may perform several event types within one task.

If a reliable task identifier is added later, the team can calculate direct task transitions using that field.

## 4. Source-Column Mapping

The mapping below uses only the documented common ActivityEvent fields.

| Source field | Derived feature(s) | Transformation |
|---|---|---|
| event_id | Event identity, duplicate checks | Preserve identifier |
| user_id | Developer grouping, sessions | Group by developer |
| source | Source counts, source switches, source diversity | Normalize to documented lowercase values |
| event_type | Event counts, event-type transitions | Preserve source-prefixed category |
| timestamp | Session start/end, event gaps, elapsed spans | Parse timezone-aware timestamp and normalize to UTC |
| project_id | Project grouping, project switches | Group and compare consecutive project values |
| metadata | Optional source-specific enrichment | Inspect only documented and validated keys; do not assume a universal task or duration field |
| duration_seconds | Explicit activity duration | Currently unavailable in ActivityEvent; use only after approved schema change and reliable population |

### Source coverage

The event naming document lists `github`, `slack`, `jira`, and `vscode` as supported by the mock runner and Source enum. Final Jira product scope remains a team decision.

The feature calculations should operate on the normalized common schema, not assume every source has identical event types or metadata.

## 5. Proposed Derived Session Output

The following is a proposed analytical output, not an existing database table:

| Output field | Type | Description |
|---|---|---|
| session_id | String | Generated session identifier |
| user_id | String | Developer identifier |
| project_id | String | Project identifier |
| session_start | DateTime UTC | First event timestamp |
| session_end | DateTime UTC | Last event timestamp |
| session_elapsed_seconds | Nullable UInt64 | Elapsed session span |
| session_event_count | UInt64 | Number of events |
| distinct_sources | UInt32 | Number of represented sources |
| project_switch_count | UInt32 | Project transitions, where calculated at developer timeline level |
| source_switch_count | UInt32 | Source transitions, where calculated at developer timeline level |
| long_gap_count | UInt32 | Within-session long inactivity gaps |

The team must decide whether these derived records belong in a separate ClickHouse table, a materialized view, or an API-level aggregation.

## 6. Calculation and Data-Quality Rules

1. Reject or quarantine events with missing required fields.
2. Normalize timestamps to UTC before sorting or comparing.
3. Deduplicate events using the agreed event identity rule.
4. Sort events by `user_id`, timestamp, and a deterministic tie-breaker.
5. Define how identical timestamps are ordered.
6. Do not combine different developers into the same session.
7. Split sessions on project changes or gaps greater than the approved session threshold.
8. Exclude invalid timestamps from time-based calculations and report their count.
9. Handle missing project IDs explicitly; do not silently treat all missing projects as one real project.
10. Keep thresholds configurable rather than hard-coded into dashboard labels.
11. Record the threshold and feature-definition version used for each calculation.
12. Distinguish unavailable values from zero values.

## 7. Assumptions and Limitations

| Assumption or limitation | Impact | Required action |
|---|---|---|
| ActivityEvent has no duration_seconds field | Actual activity duration is unavailable | Agree on a source or calculation before adding the field |
| Events are point-in-time records | Inter-event gaps do not establish continuous work | Label elapsed spans and gap metrics accurately |
| No task_id exists | Direct task-switch measurement is unavailable | Use project/source transitions only as proxies |
| No explicit interruption signal exists | Interruptions cannot be confirmed | Label long gaps as inactivity-gap proxies |
| project_id is currently documented as required | Project-based grouping depends on valid IDs | Confirm missing/unknown project handling |
| Jira scope is pending confirmation | Source coverage may change | Obtain team approval |
| Source event types differ | Event categories may not be comparable across tools | Maintain source-specific event mappings |
| Metadata is source-dependent | Task and duration details may be inconsistent | Validate individual metadata keys before use |
| Session threshold is provisional | Results depend on the threshold | Review 30-minute rule with the team |

## 8. Recommended Initial Implementation

**Phase 1 — Safe calculations using current fields**

- Normalize and sort events.
- Calculate session boundaries using the approved inactivity threshold.
- Calculate session event counts and elapsed spans.
- Calculate inter-event gap statistics.
- Calculate project and source transitions.
- Expose the distinction between observed values and proxies.

**Phase 2 — Improve measurement quality**

- Review source-specific event types and metadata.
- Determine whether reliable duration values can be obtained.
- Decide whether task identifiers can be added.
- Validate session and gap thresholds against representative data.
- Add tests for duplicate events, equal timestamps, missing project IDs, timezone handling, and session boundaries.

**Phase 3 — Dashboard and API integration**

- Display session counts and elapsed spans with clear labels.
- Display project/source transitions as proxies.
- Show unavailable duration values as unavailable, not zero.
- Include metric definitions and threshold assumptions in dashboard documentation.
- Align API response contracts with the approved derived features.

## 9. Acceptance Criteria

This specification is ready for team review when:

- [ ] The common input columns and ClickHouse mapping are confirmed.
- [ ] The team approves the session inactivity threshold.
- [ ] The team approves the long-gap threshold.
- [ ] Project and source transitions are accepted as proxies rather than direct task switches.
- [ ] The team decides how missing project IDs are handled.
- [ ] The team decides whether duration_seconds should be added to ActivityEvent.
- [ ] Derived feature calculations have automated tests.
- [ ] Dashboard and API labels accurately describe elapsed time and proxy measures.

## 10. Evidence and References

- `docs/event_naming_conventions.md` — common ActivityEvent schema, field mapping, supported source identifiers, and pending integration decisions.
- `docs/api_integration_contract.md` — documented nullable duration handling and proposed sessions endpoint.
- `docs/frontend/dashboard-data-mapping.md` — existing dashboard-to-data mapping and proposed sessions response shape.
- `database/01_initial_schema.sql` — ClickHouse schema reference; confirm the current checked-in version before implementation.
- `analytics/developer_activity_summary.py` — existing source-level and developer-level activity summaries.

**Prepared by:** Lav Kumar  
**Role:** Team Lead & Data Pipeline Integration Engineer  
**Assignment:** 22 December 2026 — Feature engineering design
