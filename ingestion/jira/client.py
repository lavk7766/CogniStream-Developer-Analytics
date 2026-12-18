
from __future__ import annotations

import logging
import re

from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from ingestion.common.schema import ActivityEvent, Source
from ingestion.common.http_client import HttpJsonClient


logger = logging.getLogger("cognistream.jira")


class JiraCloudClient:
    """Read-only Jira Cloud activity extraction client."""

    ISSUE_FIELDS = [
        "created",
        "creator",
        "issuetype",
        "priority",
        "status",
        "assignee",
        "reporter",
        "project",
        "labels",
        "updated",
    ]

    def __init__(
        self,
        base_url: str,
        email: str | None = None,
        api_token: str | None = None,
        project_key: str = "COG",
        project_id: str = "COGNI-CORE",
        per_page: int = 100,
        max_pages: int = 20,
        http_client: Any | None = None,
        user_mapping: dict[str, str] | None = None,
    ) -> None:

        parsed_url = urlparse(base_url)

        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ValueError("A valid HTTPS Jira Cloud URL is required")

        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", project_key):
            raise ValueError("Invalid Jira project key")

        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100")

        if max_pages < 1:
            raise ValueError("max_pages must be positive")

        self.base_url = base_url.rstrip("/")
        self.project_key = project_key
        self.project_id = project_id
        self.per_page = per_page
        self.max_pages = max_pages
        self.user_mapping = user_mapping or {}

        self._owns_http_client = http_client is None

        if http_client is None:

            if not email or not api_token:
                raise ValueError(
                    "Jira email and API token are required"
                )

            self.http = HttpJsonClient(
                base_url=self.base_url,
                auth=(email, api_token),
                timeout=(3.05, 15),
                max_attempts=3,
                backoff_factor=0.5,
            )

        else:
            self.http = http_client

        self.api_prefix = "rest/api/3"

    @staticmethod
    def parse_timestamp(value: str) -> datetime:
        """Parse Jira timezone-aware timestamps."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError("Jira timestamp is missing")

        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if (
            timestamp.tzinfo is None
            or timestamp.utcoffset() is None
        ):
            raise ValueError(
                "Jira timestamp must include timezone"
            )

        return timestamp

    def map_user(self, user: dict | None) -> str:
        """Map Jira account IDs to internal developer IDs."""

        if not isinstance(user, dict):
            return "unknown"

        account_id = user.get("accountId")

        if not account_id:
            return "unknown"

        return self.user_mapping.get(account_id, account_id)

    def make_event(
        self,
        event_id: str,
        user: dict | None,
        event_type: str,
        timestamp: str,
        metadata: dict,
    ) -> ActivityEvent:

        return ActivityEvent(
            event_id=event_id,
            user_id=self.map_user(user),
            source=Source.JIRA,
            event_type=event_type,
            timestamp=self.parse_timestamp(timestamp),
            project_id=self.project_id,
            metadata=metadata,
        )

    def search_issues(self) -> list[dict]:
        """Retrieve Jira issues using enhanced JQL pagination."""

        jql = (
            f"project = {self.project_key} "
            "ORDER BY created ASC"
        )

        issues = []
        next_page_token = None
        seen_tokens = set()

        for page in range(1, self.max_pages + 1):

            params = {
                "jql": jql,
                "maxResults": self.per_page,
                "fields": self.ISSUE_FIELDS,
            }

            if next_page_token:
                params["nextPageToken"] = next_page_token

            logger.info(
                "Searching Jira project %s, page %d",
                self.project_key,
                page,
            )

            response = self.http.get_json(
                f"{self.api_prefix}/search/jql",
                params=params,
            )

            if not isinstance(response, dict):
                raise ValueError("Invalid Jira search response")

            page_issues = response.get("issues")

            if not isinstance(page_issues, list):
                raise ValueError(
                    "Jira search response is missing issues"
                )

            if not all(isinstance(issue, dict) for issue in page_issues):
                raise ValueError("Invalid Jira issue records")

            issues.extend(page_issues)

            logger.info(
                "Jira search page %d returned %d issues",
                page,
                len(page_issues),
            )

            is_last = response.get("isLast")

            if not isinstance(is_last, bool):
                raise ValueError(
                    "Jira search response is missing isLast"
                )

            if is_last:
                break

            new_token = response.get("nextPageToken")

            if not isinstance(new_token, str) or not new_token:
                raise ValueError(
                    "Missing nextPageToken on non-final page"
                )

            if new_token in seen_tokens:
                raise ValueError(
                    "Repeated Jira pagination token detected"
                )

            seen_tokens.add(new_token)
            next_page_token = new_token

        else:
            raise RuntimeError(
                "Jira issue search exceeded maximum page limit"
            )

        logger.info(
            "Jira issue search completed: %d issues",
            len(issues),
        )

        return issues

    def normalize_issue(
        self,
        issue: dict,
    ) -> ActivityEvent:
        """Convert a Jira issue into an issue-created event."""

        fields = issue.get("fields") or {}

        issue_key = issue.get("key")
        issue_id = issue.get("id")
        created_at = fields.get("created")

        if not issue_key or not issue_id or not created_at:
            raise ValueError(
                "Jira issue is missing key, ID or creation timestamp"
            )

        creator = fields.get("creator")

        issue_type = fields.get("issuetype") or {}
        priority = fields.get("priority") or {}
        status = fields.get("status") or {}
        assignee = fields.get("assignee") or {}

        metadata = {
            "issue_key": issue_key,
            "issue_type": issue_type.get("name"),
            "priority": priority.get("name"),
            "status": status.get("name"),
            "assignee_account_id": assignee.get("accountId"),
            "labels": fields.get("labels") or [],
        }

        return self.make_event(
            event_id=f"jira:{issue_id}:created",
            user=creator,
            event_type="jira.issue.created",
            timestamp=created_at,
            metadata=metadata,
        )

    def fetch_changelogs(
        self,
        issue: dict,
    ) -> list[ActivityEvent]:
        """Extract issue status, assignment and general updates."""

        issue_key = issue.get("key")

        if not issue_key:
            raise ValueError("Issue key is required for changelog")

        path = (
            f"{self.api_prefix}/issue/"
            f"{issue_key}/changelog"
        )

        start_at = 0
        events = []

        for page in range(1, self.max_pages + 1):

            params = {
                "startAt": start_at,
                "maxResults": self.per_page,
            }

            response = self.http.get_json(
                path,
                params=params,
            )

            if not isinstance(response, dict):
                raise ValueError("Invalid Jira changelog response")

            histories = response.get("values")

            if not isinstance(histories, list):
                raise ValueError(
                    "Jira changelog response is missing values"
                )

            if not all(isinstance(item, dict) for item in histories):
                raise ValueError("Invalid Jira changelog records")

            total = response.get("total")
            is_last = response.get("isLast")

            if not isinstance(total, int) or total < 0:
                raise ValueError("Invalid Jira changelog total")

            if not isinstance(is_last, bool):
                raise ValueError("Invalid Jira changelog isLast")

            for history in histories:

                history_id = history.get("id")
                created_at = history.get("created")
                author = history.get("author")
                items = history.get("items") or []

                if not history_id or not created_at:
                    logger.warning(
                        "Skipping incomplete changelog for %s",
                        issue_key,
                    )
                    continue

                status_changes = []
                assignment_changes = []
                general_changes = []

                for item_index, item in enumerate(items):

                    field_name = str(
                        item.get("field", "")
                    ).lower()

                    if field_name == "status":
                        status_changes.append(
                            (item_index, item)
                        )

                    elif field_name == "assignee":
                        assignment_changes.append(
                            (item_index, item)
                        )

                    else:
                        general_changes.append(item)

                for item_index, item in status_changes:

                    events.append(
                        self.make_event(
                            event_id=(
                                f"jira:{issue_key}:"
                                f"history:{history_id}:"
                                f"status:{item_index}"
                            ),
                            user=author,
                            event_type="jira.issue.status_changed",
                            timestamp=created_at,
                            metadata={
                                "issue_key": issue_key,
                                "from_status": item.get("fromString"),
                                "to_status": item.get("toString"),
                            },
                        )
                    )

                for item_index, item in assignment_changes:

                    events.append(
                        self.make_event(
                            event_id=(
                                f"jira:{issue_key}:"
                                f"history:{history_id}:"
                                f"assignee:{item_index}"
                            ),
                            user=author,
                            event_type="jira.issue.assigned",
                            timestamp=created_at,
                            metadata={
                                "issue_key": issue_key,
                                "assignee_from": item.get("fromString"),
                                "assignee_to": item.get("toString"),
                            },
                        )
                    )

                if general_changes:

                    events.append(
                        self.make_event(
                            event_id=(
                                f"jira:{issue_key}:"
                                f"history:{history_id}:updated"
                            ),
                            user=author,
                            event_type="jira.issue.updated",
                            timestamp=created_at,
                            metadata={
                                "issue_key": issue_key,
                                "changed_fields": [
                                    item.get("field")
                                    for item in general_changes
                                ],
                            },
                        )
                    )

            if is_last:
                break

            if not histories:
                raise ValueError(
                    "Empty changelog page returned before completion"
                )

            start_at += len(histories)

        else:
            raise RuntimeError(
                f"Jira changelog pagination limit exceeded for {issue_key}"
            )

        return events

    def fetch_worklogs(
        self,
        issue: dict,
    ) -> list[ActivityEvent]:
        """Extract time-tracking worklogs for an issue."""

        issue_key = issue.get("key")
        issue_id = issue.get("id")

        if not issue_key or not issue_id:
            raise ValueError("Issue key and ID are required for worklogs")

        path = (
            f"{self.api_prefix}/issue/"
            f"{issue_key}/worklog"
        )

        start_at = 0
        events = []

        for page in range(1, self.max_pages + 1):

            params = {
                "startAt": start_at,
                "maxResults": self.per_page,
            }

            response = self.http.get_json(
                path,
                params=params,
            )

            if not isinstance(response, dict):
                raise ValueError("Invalid Jira worklog response")

            worklogs = response.get("worklogs")

            if not isinstance(worklogs, list):
                raise ValueError(
                    "Jira worklog response is missing worklogs"
                )

            if not all(isinstance(item, dict) for item in worklogs):
                raise ValueError("Invalid Jira worklog records")

            total = response.get("total")

            if not isinstance(total, int) or total < 0:
                raise ValueError("Invalid Jira worklog total")

            for worklog in worklogs:

                worklog_id = worklog.get("id")
                started = worklog.get("started")

                if not worklog_id or not started:
                    logger.warning(
                        "Skipping incomplete worklog for %s",
                        issue_key,
                    )
                    continue

                author = worklog.get("author")

                events.append(
                    self.make_event(
                        event_id=(
                            f"jira:{issue_id}:worklog:{worklog_id}"
                        ),
                        user=author,
                        event_type="jira.worklog.logged",
                        timestamp=started,
                        metadata={
                            "issue_key": issue_key,
                            "time_spent_seconds": (
                                worklog.get("timeSpentSeconds", 0)
                            ),
                        },
                    )
                )

            if start_at + len(worklogs) >= total:
                break

            if not worklogs:
                raise ValueError(
                    "Empty worklog page returned before completion"
                )

            start_at += len(worklogs)

        else:
            raise RuntimeError(
                f"Jira worklog pagination limit exceeded for {issue_key}"
            )

        return events

    def fetch_events(
        self,
        include_changelogs: bool = True,
        include_worklogs: bool = True,
    ) -> list[ActivityEvent]:
        """Extract and combine Jira developer activity."""

        logger.info(
            "Starting Jira extraction for project %s",
            self.project_key,
        )

        issues = self.search_issues()
        events = []

        for issue in issues:

            events.append(self.normalize_issue(issue))

            issue_key = issue.get("key")

            logger.info(
                "Extracting activity for Jira issue %s",
                issue_key,
            )

            if include_changelogs:
                events.extend(
                    self.fetch_changelogs(issue)
                )

            if include_worklogs:
                events.extend(
                    self.fetch_worklogs(issue)
                )

        event_ids = [event.event_id for event in events]

        if len(event_ids) != len(set(event_ids)):
            raise ValueError(
                "Duplicate Jira event IDs detected"
            )

        events.sort(
            key=lambda event: event.timestamp
        )

        logger.info(
            "Jira extraction completed: %d events from %d issues",
            len(events),
            len(issues),
        )

        return events

    def close(self) -> None:
        """Close an internally created HTTP client."""

        if self._owns_http_client:
            self.http.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
