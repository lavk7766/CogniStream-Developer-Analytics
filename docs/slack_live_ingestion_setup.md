# CogniStream Slack Live Ingestion Setup

## Scope of this first implementation

The live Slack client reads message history from explicitly configured channels and converts ordinary user-authored messages into the existing `ActivityEvent` schema. It does not store message text. The first version skips bot messages, messages without a Slack `user` ID, and system subtypes such as channel joins, edits and deletions. It retains ordinary messages, thread broadcasts and file-share messages when they have a user ID.

Thread replies are not fetched by default. Enable them with `--slack-include-thread-replies`; this makes additional `conversations.replies` API calls for parent messages with replies.

## Slack app setup

Create an internal Slack app in the workspace that owns the channels. Under **OAuth & Permissions**, add these Bot Token Scopes:

- `channels:history` for public-channel message history.
- `groups:history` for private-channel message history, if private channels are in scope.

Install or reinstall the app after changing scopes. Invite the bot to each channel being ingested. The bot must be a member of a channel to read that channel's history.

The first implementation takes channel IDs explicitly, so it does not require `channels:read` / `groups:read` for channel discovery. Copy channel IDs from Slack and configure them as a comma-separated list.

## Environment variables

Set these in the PowerShell session used to run CogniStream (do not commit the token):

```powershell
$env:SLACK_BOT_TOKEN = "xoxb-REPLACE_WITH_YOUR_BOT_TOKEN"
$env:SLACK_CHANNEL_IDS = "C0123456789,C0987654321"
```

Do not paste the token into source code, logs, commits, or chat.

## Commands

Mock mode remains the default:

```powershell
python -m ingestion.runner --count-per-source 25 --output data/generated/unified_events_mock.json
```

Live Slack with mock GitHub and VS Code:

```powershell
python -m ingestion.runner --slack-mode live --per-page 100 --slack-max-pages 5 --output data/generated/unified_events_slack_live.json
```

Live Slack with thread replies included:

```powershell
python -m ingestion.runner --slack-mode live --slack-include-thread-replies --per-page 100 --slack-max-pages 5 --output data/generated/unified_events_slack_live_with_threads.json
```

Both commands read `SLACK_BOT_TOKEN` and `SLACK_CHANNEL_IDS` from the environment.

Run unit tests:

```powershell
python -m unittest tests.test_slack_client tests.test_http_client_retry_after -v
python -m unittest discover -s tests -v
```

Validate a generated dataset:

```powershell
python -m ingestion.common.validation data/generated/unified_events_slack_live.json
```

## Data mapping and limitations

- `event_id`: stable value built from channel ID and Slack message timestamp.
- `user_id`: Slack user ID by default. This is not automatically the same identity as the GitHub user ID; supply an identity mapping before cross-source per-developer analytics.
- `source`: `slack`.
- `event_type`: `slack.message.created` or `slack.message.thread_reply`.
- `timestamp`: Slack message `ts`, converted to timezone-aware UTC.
- `project_id`: `null` by default because a Slack channel is not inherently a CogniStream project.
- `metadata`: `channel_id`, optional configured `channel_name`, `message_ts`, optional `thread_ts`, `reply_count`, reaction count, subtype and client message ID. Message text is deliberately excluded.

Slack's Web API uses cursor pagination; the client follows `response_metadata.next_cursor` and does not infer completion from the number of messages in a page. The configured `max_pages` is a safety bound.

Rate limits vary by app installation and Slack method. Some unlisted third-party installs outside the Marketplace are limited to one `conversations.history` request per minute and 15 messages per request; internal workspace apps are treated differently. Start with one authorized channel and a small extraction. The shared HTTP helper honors a numeric `Retry-After` header on HTTP 429 responses. If the header is missing or invalid, it falls back to exponential backoff. A long server-provided delay can therefore pause the run; this is deliberate rate-limit compliance.

Messages without a user ID (including many bot/system events) are skipped. Thread replies are absent unless explicitly enabled. The initial client does not discover channels, fetch user profiles, map Slack IDs to canonical CogniStream IDs automatically, or infer project IDs from channel names.
