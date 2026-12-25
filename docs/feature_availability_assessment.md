# CogniStream — Feature Availability Assessment

**Owner:** Aditya Singh Bisht (EDDY)  
**Area:** Python ingestion / event-schema-to-analytics handoff  
**Assessment date:** 25 December 2026  
**Status:** Schema-level assessment; proxy definitions are recommendations, not implemented KPI calculations.

## 1. Purpose and scope

This document assesses which developer flow-state and cognitive-load features can be derived from the current normalized activity-event schema and its ClickHouse mapping. It separates:

- **Directly available data:** values explicitly captured in an event or database column.
- **Calculated features:** deterministic aggregations of directly available fields.
- **Proxies / inferences:** estimates that depend on thresholds or assumptions and must not be described as direct measurements.
- **Unavailable features:** measurements for which the current event payloads do not contain the required signals.

The active ingestion sources in the current branch are **GitHub, Slack, and VS Code**. GitHub has a live API extraction path. Slack and VS Code are still generated through mock sources; VS Code is not yet a live IDE telemetry integration. Jira is not part of the active runner scope described by the current branch.

This is a data-availability assessment. It does not claim that the listed analytical metrics have already been implemented, calibrated, or validated against real developer behaviour.

## 2. Current event and ClickHouse fields

### 2.1 Normalized event fields

The common event record contains the following top-level fields:

| Normalized field | Meaning | Availability / notes |
|---|---|---|
| `event_id` | Unique event identifier | Direct. Used for deduplication and stable event ordering. |
| `user_id` | Developer identity | Direct, subject to identity consistency across sources. |
| `source` | Originating system, e.g. `github`, `slack`, `vscode` | Direct. Identifies a tool/source, not necessarily a task. |
| `event_type` | Source-specific activity category | Direct. Its taxonomy differs by source. |
| `timestamp` | Event occurrence time | Direct. Timestamps are validated as timezone-aware and normalized to UTC. |
| `project_id` | Project associated with the event | Direct but nullable in the current event/ClickHouse mapping. It may be too coarse to identify a task. |
| `metadata` | Source- and event-specific attributes | Direct JSON/object payload. Keys vary by event type and source; it is not a guaranteed common set of columns. |
| `duration_seconds` | Optional event-duration value in the processed-data mapping | Nullable. Current handoff maps it to `null`; current records therefore do not provide measured activity duration. Validation of this field does not make a null value measurable. |

There is no universal top-level `session_id`, `task_id`, `started_at`, `ended_at`, `is_active`, `is_idle`, heartbeat, notification-delivery, or interruption-cause field in the common event contract documented for this assessment.

### 2.2 ClickHouse mapping

The current table contract maps event data as follows:

| Normalized event field | `processed_events` column | Notes |
|---|---|---|
| `event_id` | `event_id` | Event identity. |
| `user_id` | `user_id` | Developer identity. |
| `project_id` | `project_id` | `Nullable(String)`. |
| `source` | `source` | Low-cardinality source name. |
| `event_type` | `event_type` | Low-cardinality event category. |
| `timestamp` | `event_timestamp` | `DateTime64(3, 'UTC')`. |
| `duration_seconds` | `duration_seconds` | `Nullable(UInt32)`; currently exported as `NULL`. |
| `metadata` | `metadata` | JSON-serialized string. Query nested values from JSON only where the key is present and validated. |
| Database-generated | `ingested_at` | Database default; ingestion time, not developer activity time. |

For `raw_events`, `source` maps to `source` and the serialized normalized event maps to `raw_payload`. `raw_record_id` and `ingested_at` are database-generated. The current raw payload is the serialized normalized `ActivityEvent`, not an untouched upstream API response.

### 2.3 Source-specific metadata usable for context

The following metadata paths are useful where present in the event payload. They are not interchangeable, and they are not guaranteed on every event:

| Source | Metadata path(s) | Potential meaning | Qualification |
|---|---|---|---|
| GitHub | `metadata.repository` | Repository context | Present in the reviewed GitHub event examples. |
| GitHub | `metadata.branch` | Branch context for commits/pushes | Present on relevant GitHub event types, not every event. |
| GitHub | `metadata.source_branch`, `metadata.target_branch` | PR branch context | PR workflow context; does not prove the developer was actively working in either branch at that timestamp. |
| GitHub | `metadata.issue_number`, `metadata.pull_request_number` | Issue/PR work-item reference | Different identifier namespaces; do not assume they identify the same task without a link. |
| GitHub | `metadata.review_state` | Review outcome/category | Workflow state, not work duration or attention. |
| Slack | `metadata.channel` | Communication-channel context | Available in the mock Slack data examples; live Slack payload coverage is not yet established. |
| VS Code | `metadata.workspace` | IDE workspace context | Useful as a coarse project/context identifier when emitted. |
| VS Code | `metadata` file-edit attributes | File-edit activity detail | The VS Code generator tests cover file-edit metadata; use only the exact keys emitted by the checked-in generator. |
| VS Code | `metadata` session-related attributes | Synthetic/session grouping context | Generator tests cover session metadata. A universal top-level session identifier is not part of the common schema; verify the concrete metadata key and its consistency before using it as a cross-source session key. |

The metadata object is semi-structured. A missing key must be treated as unknown, not as an empty value shared by all events.

## 3. Session features derivable from the current schema

A session can be **inferred** by grouping a user's chronological events and applying a configurable inactivity-gap threshold. It is not directly observed unless a source-specific session identifier is present and trustworthy.

Let events be sorted by `user_id`, `timestamp`, and then `event_id`. For each user, define:

`gap_i = timestamp_i - timestamp_(i-1)`

Start a new inferred session when there is no previous event for that user or when `gap_i` exceeds a configured threshold `T`. The threshold is an analytics assumption and must be documented/configurable (for example, 30 minutes as an initial rule to evaluate, not a fact captured by the schema).

| Session feature | Availability | Exact input mapping / calculation | Interpretation and caveat |
|---|---|---|---|
| Event activity timeline | Direct + aggregation | `user_id`, `timestamp`, `source`, `event_type` | Timeline of observed events only; it is not a continuous activity trace. |
| Inferred session start | Calculated proxy | `user_id`, `timestamp`; first event after start/new-session boundary | First observed event, not necessarily the actual time work began. |
| Inferred session end | Calculated proxy | `user_id`, `timestamp`; last event before next gap greater than `T` or end of available data | Last observed event, not necessarily the time work stopped. |
| Observed session span | Calculated proxy | `max(timestamp) - min(timestamp)` per inferred session | Elapsed wall-clock span between first and last observed events. **Not active work duration.** |
| Events per session | Calculated | Count of `event_id` per inferred session | Event volume; sources with more frequent instrumentation can dominate. |
| Session event rate | Calculated | Event count / observed session span; `event_id`, `timestamp` | Undefined or separately handled for zero-span/single-event sessions. Not a keystroke or productivity rate. |
| Session source mix | Calculated | Distinct/count of `source` per inferred session | Tool/source coverage, not proof of context switching. |
| Session project mix | Calculated | Distinct/count of non-null `project_id` per inferred session | Project-level diversity; depends on quality and granularity of `project_id`. |
| Session repository/branch/workspace mix | Proxy | GitHub `metadata.repository`, `metadata.branch`; VS Code `metadata.workspace` | More specific context than `project_id`, but source-specific and not fully normalized. |
| Session day/time distribution | Calculated | `timestamp` converted to UTC or an explicitly selected reporting timezone | Describes when observed events occurred; timezone choice must be stated. |
| Session overlap with communication activity | Proxy | Same `user_id`, timestamps, inferred session bounds, `source='slack'` and Slack `event_type` | Indicates communication events occurred during an inferred session; does not prove the developer saw a notification. |

**Important:** A session span of 90 minutes means there are observed events spanning 90 minutes. It does not mean the developer worked continuously for 90 minutes. A single-event session may have a zero calculated span while the actual action took non-zero time.

## 4. Activity-duration features: possible vs unavailable

### 4.1 What is possible now

| Feature | Availability | Exact mapping / calculation | Qualification |
|---|---|---|---|
| Sum of explicitly recorded event durations | Conditionally possible | `processed_events.duration_seconds` where value `IS NOT NULL`; sum by `user_id`, `source`, date, or session | The schema column is nullable, and the current handoff exports `NULL`. Until non-null measured values are actually supplied, this metric has no current measured coverage. |
| Observed event-to-event elapsed gap | Calculated | Difference between consecutive `event_timestamp` values for a `user_id` | Measures time between observations, not duration of either event and not necessarily idle time. |
| Observed session span | Calculated proxy | Last `event_timestamp` minus first `event_timestamp` in an inferred session | Elapsed span only; not active duration. |
| Time between two lifecycle events | Conditionally calculable | Two `event_timestamp` values associated with a common entity, e.g. PR opened and PR merged, plus `metadata.pull_request_number` | Measures workflow elapsed time, not a developer's active work time; attribution to a person may be ambiguous. |
| Recorded Jira worklog duration | Not available in current active scope | No active Jira source in the current runner | Earlier prototype examples may contain Jira worklog events, but Jira is not an active current source and worklogs are reported/project-entered time, not necessarily instrumented active time. |

### 4.2 What is unavailable in current data

The following cannot be calculated as actual measurements from the current common event payloads:

- Actual active coding/work time per event, session, project, or task.
- Continuous focus time or uninterrupted active time.
- Idle time, away-from-keyboard time, or break duration.
- Exact start and end times of an activity, where only a point-in-time event timestamp exists.
- Time actively spent in a file, editor, repository, branch, issue, or PR.
- Time spent reading, thinking, debugging, or planning without emitting an event.

`duration_seconds = NULL` must remain unknown/null. It must not be replaced by the next event gap, session span, a default value, or zero and then labelled as activity duration. Duration validation only validates a supplied value; it does not create a measurement.

## 5. Interruption proxies

The current event stream contains activity observations, not explicit interruption events. The following can be reported only as **proxies**:

| Interruption proxy | Exact source-column mapping | Possible calculation | What it does / does not mean |
|---|---|---|---|
| Long observation gap | `user_id`, `event_timestamp` (from `timestamp`) | Flag same-user gaps above configurable threshold `G` | A period with no captured event. Could be a break, quiet work, missing instrumentation, offline work, or interruption. It is not itself proof of an interruption. |
| Slack activity during an inferred IDE session | `user_id`, `timestamp`, `source`, `event_type`; optionally `metadata.channel` | Count Slack events between inferred session start/end for same user | Communication co-occurrence. Does not prove a message was delivered as a notification, viewed, or caused a pause. |
| Cross-source event interleaving | `user_id`, `timestamp`, `source` | Count source transitions or count non-IDE source events inside a VS Code-derived session window | Tool/source interleaving proxy. Different tools can relate to the same task, so it is not a task-switch count. |
| Communication burst near IDE activity | `user_id`, `timestamp`, `source='slack'`, `event_type`, optional `metadata.channel` | Count Slack events in a defined window around VS Code events | Communication intensity near IDE observations. The time window and same-user identity mapping are assumptions. |
| Event silence after a communication event | `user_id`, `timestamp`, `source`, `event_type` | Compare the next observed event time after a Slack event with baseline gaps | Temporal association only; cannot infer causation or that the message interrupted work. |

### Interruption metrics that are not supported

The current schema cannot identify the exact number of interruptions, interruption source/cause, notification delivery time, whether a developer saw or acknowledged a message, interruption start/end, recovery time, or whether attention actually moved away from the current task. Slack message creation time is not equivalent to recipient notification time or read time.

## 6. Task-switch proxies

A task switch is a change in the work item being actively handled. The schema does not contain a normalized universal `task_id` or an explicit `task_switched` event. The following can be calculated as **context-change proxies**, provided the metadata key is present:

| Task/context-switch proxy | Exact source-column mapping | Possible calculation | Qualification |
|---|---|---|---|
| Project change | `user_id`, `timestamp`, `project_id` | Compare current non-null `project_id` with previous event's value for the same user | Coarse proxy; nulls and one shared project ID can hide real switches. |
| GitHub repository change | `user_id`, `timestamp`, `source`, `metadata.repository` | Compare repository with the previous GitHub repository context for that user | Repository transition, not necessarily a task transition; the developer may work on multiple tasks in one repo. |
| GitHub branch change | `user_id`, `timestamp`, `source`, `metadata.branch` | Compare branch on commit/push-type events | Branch is a useful work-context proxy. PR `source_branch`/`target_branch` describe workflow relationships and must not automatically be interpreted as the active branch. |
| VS Code workspace change | `user_id`, `timestamp`, `source`, `metadata.workspace` | Compare workspace across VS Code events | Workspace change is a coarse IDE-context switch; one workspace may contain multiple tasks and one task may span multiple workspaces. |
| File-context change | `user_id`, `timestamp`, `source`, VS Code file-edit metadata in `metadata` | Compare the exact file identifier/path emitted by the generator, if present | File changes may be normal within one task; confirm the key and avoid treating every file edit as a task switch. |
| GitHub issue/PR reference change | `user_id`, `timestamp`, `source`, `metadata.issue_number`, `metadata.pull_request_number` | Compare consecutive non-null references within their own identifier type | Work-item proxy. Issue and PR IDs are different namespaces; linkage is not available unless an explicit relationship is ingested. |
| Slack channel change | `user_id`, `timestamp`, `source`, `metadata.channel` | Compare channel across Slack events | Communication-channel change, not necessarily task change. |
| Source/tool transition | `user_id`, `timestamp`, `source` | Compare current `source` with previous `source` | A tool-switch proxy only. GitHub → Slack → VS Code may all concern the same task. Do not label this alone as a task switch. |

A conservative first implementation should calculate separate counts for **project changes**, **repository changes**, **branch changes**, **workspace changes**, **work-item reference changes**, and **source/tool transitions**. Do not combine them into a single “task switches” KPI until the team defines a normalized context key and validates it against representative sequences.

## 7. Exact feature-to-column mapping summary

| Feature family | Direct columns | Metadata paths | Derived operation | Classification |
|---|---|---|---|---|
| Activity timeline | `user_id`, `timestamp`, `source`, `event_type`, `event_id` | None required | Sort/group/count events | Direct + aggregation |
| Inferred sessions | `user_id`, `timestamp`, `event_id` | Optional source-specific session metadata | Gap-threshold grouping | Proxy |
| Session start/end | `user_id`, `timestamp` | Optional session metadata | First/last observed timestamp | Proxy |
| Session span | `user_id`, `timestamp` | None required | `max(timestamp) - min(timestamp)` | Proxy; not active time |
| Event duration | `duration_seconds` (ClickHouse) | None | Sum/aggregate non-null values | Conditionally direct; currently NULL in handoff |
| Event gap | `user_id`, `timestamp` | None | Consecutive timestamp difference | Calculated elapsed gap, not duration |
| Communication overlap | `user_id`, `timestamp`, `source`, `event_type` | `metadata.channel` if present | Count Slack events within inferred session window | Proxy |
| Project switch | `user_id`, `timestamp`, `project_id` | None | Compare adjacent non-null project IDs | Proxy |
| Repository/branch switch | `user_id`, `timestamp`, `source` | `metadata.repository`, `metadata.branch` | Compare adjacent context values | Proxy |
| Workspace/file switch | `user_id`, `timestamp`, `source` | `metadata.workspace`, file-edit metadata | Compare adjacent context values | Proxy |
| Work-item switch | `user_id`, `timestamp`, `source` | `metadata.issue_number`, `metadata.pull_request_number` | Compare same-type identifiers | Proxy |
| Tool/source switch | `user_id`, `timestamp`, `source` | None | Compare adjacent source values | Proxy; not task switching |

## 8. Missing fields and recommended additions

To move from inferred proxies to stronger measurements, the event contract would need some or all of the following:

| Missing field / signal | Why it is needed |
|---|---|
| `session_id` at common event level | Stable session grouping across event sources. Source-specific synthetic session metadata is not a universal substitute. |
| `activity_started_at` and `activity_ended_at`, or explicit start/stop event pairs | Actual event/activity intervals instead of point timestamps. |
| Measured `duration_seconds` with documented provenance | Activity-duration aggregation. Must represent measured/recorded duration, not a guessed timestamp gap. |
| `activity_state` such as `active`, `idle`, `locked`, `away` | Distinguish active use from inactivity. |
| Periodic heartbeat / foreground-window signals | Detect periods with active IDE presence and idle/away transitions. |
| Normalized `context_id` / `task_id` / `work_item_id` | Identify the same task consistently across GitHub, Slack, and IDE events. |
| `app_name`, `window_title` or normalized `workspace_id` | Establish foreground application and context with a clear collection policy. |
| Notification created/delivered/shown/read/acknowledged events and timestamps | Measure potential external interruptions and distinguish message creation from user exposure. |
| Interruption start/end or focus-loss/focus-return events | Measure interruption duration and recovery time. |
| Explicit `parent_event_id` / linked issue-PR-task identifiers | Link workflow events to a common task. |
| Cross-source identity mapping | Ensure the same real developer is represented by the same `user_id` in each source. |
| Collection/source quality indicators | Account for sampling gaps, API polling cadence, dropped events, and offline periods. |

## 9. Assumptions and limitations

1. **Identity:** Metrics grouped by `user_id` assume IDs are stable and correctly mapped across GitHub, Slack, and VS Code. A mismatch can create false session boundaries or hide cross-source activity.
2. **Timestamp:** `timestamp` is treated as event occurrence time and normalized to UTC. `ingested_at` is storage/arrival time and must not be substituted for activity time.
3. **Event sparsity:** GitHub commits, reviews, issues, and pull requests are sparse workflow events. They do not continuously represent coding activity. Slack events represent communication actions, not necessarily attention. VS Code mock events are synthetic and are not yet live IDE telemetry.
4. **Thresholds:** Inactivity and proximity windows (`T`, `G`, and any Slack-to-IDE window) are analysis parameters, not captured facts. They require team agreement, sensitivity analysis, and documentation.
5. **Metadata variability:** JSON metadata differs by source and event type. Missing or null metadata must remain unknown. Do not assume every event has a repository, branch, channel, workspace, file, issue, or PR identifier.
6. **Project granularity:** `project_id` can be null or too broad to represent an individual task. One project may contain many independent work items.
7. **Activity duration:** Current handoff maps `duration_seconds` to `NULL`. The event timestamps and inferred session spans do not make up for the missing duration measurement.
8. **Causality:** Temporal proximity between a Slack event and an IDE event does not prove that a notification interrupted the developer or caused a context switch.
9. **Sample representativeness:** The latest demonstrated hybrid run contained 61 live GitHub events and 25 mock Slack plus 25 mock VS Code events. Metrics over this mixed dataset must label source provenance; they are not a fully live multi-source observation.
10. **Cognitive load:** None of the current event columns directly measure cognitive load, focus quality, frustration, or mental effort. Any such score would be a modelled indicator requiring a separately specified and validated methodology.

## 10. Recommended reporting language

Use these labels in SQL models and dashboard cards:

- **“Observed events”** for direct source records and counts.
- **“Inferred session”** and **“observed session span”** for inactivity-threshold groupings and first-to-last event elapsed time.
- **“Potential interruption proxy”** for long event gaps or communication events within inferred session windows.
- **“Context-change proxy”** for project/repository/branch/workspace/file/work-item changes.
- **“Tool/source transition”** for changes in `source`.
- **“Measured duration”** only when `duration_seconds` is non-null and its measurement method is documented.

Do not label event gaps or session spans as active duration, idle time, interruption duration, recovery time, or definitive task-switch counts.

## 11. Conclusion

The current schema supports reliable event timelines, event/source distributions, and a set of useful session, interruption, and context-change **proxies**. It does not currently provide enough instrumentation to measure true active work duration, idle time, notification-caused interruptions, interruption recovery, or definitive task switches. The immediate analytics layer can proceed with clearly labelled proxies, while the missing fields in Section 8 should be considered for a future schema revision before stronger claims are made.
