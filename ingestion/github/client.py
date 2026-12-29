
from __future__ import annotations

import logging

from datetime import datetime
from typing import Any

from ingestion.common.schema import ActivityEvent, Source
from ingestion.common.http_client import HttpJsonClient


logger = logging.getLogger("cognistream.github")


GITHUB_API_VERSION = "2026-03-10"


class GitHubRepositoryClient:
    """Read-only GitHub repository activity extractor."""

    def __init__(
        self,
        owner: str,
        repo: str,
        token: str | None = None,
        project_id: str = "COGNI-CORE",
        per_page: int = 100,
        max_pages: int = 20,
        http_client: Any | None = None,
        user_mapping: dict[str, str] | None = None,
    ) -> None:

        if not owner.strip() or not repo.strip():
            raise ValueError("GitHub owner and repo are required")

        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100")

        if max_pages < 1:
            raise ValueError("max_pages must be positive")

        self.owner = owner
        self.repo = repo.removesuffix(".git")
        self.project_id = project_id
        self.per_page = per_page
        self.max_pages = max_pages
        self.user_mapping = user_mapping or {}

        self.repository = f"{owner}/{self.repo}"

        self._owns_http_client = http_client is None

        if http_client is None:
            self.http = HttpJsonClient(
                base_url="https://api.github.com",
                token=token,
                timeout=(3.05, 15),
                max_attempts=3,
                backoff_factor=0.5,
            )

            self.http.headers.update({
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": GITHUB_API_VERSION,
            })
        else:
            self.http = http_client

        self.base_path = (
            f"repos/{self.owner}/{self.repo}"
        )

    @staticmethod
    def _parse_timestamp(value: str) -> datetime:
        """Parse a timezone-aware GitHub ISO timestamp."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError("GitHub timestamp is missing")

        timestamp = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if (
            timestamp.tzinfo is None
            or timestamp.utcoffset() is None
        ):
            raise ValueError("GitHub timestamp must include timezone")

        return timestamp

    def _user_id(self, user: dict | None) -> str:
        """Resolve GitHub login to a project developer ID."""

        login = user.get("login") if isinstance(user, dict) else None

        if not login:
            return "unknown"

        return self.user_mapping.get(login, login)

    def _get_paginated(
        self,
        endpoint: str,
        extra_params: dict | None = None,
    ) -> list[dict]:
        """Retrieve all pages from a GitHub list endpoint."""

        results = []

        for page in range(1, self.max_pages + 1):

            params = {
                **(extra_params or {}),
                "per_page": self.per_page,
                "page": page,
            }

            response = self.http.get_json(
                f"{self.base_path}/{endpoint}",
                params=params,
            )

            if not isinstance(response, list):
                raise ValueError(
                    f"GitHub {endpoint} response must be a list"
                )

            if not all(isinstance(item, dict) for item in response):
                raise ValueError(
                    f"GitHub {endpoint} contains invalid records"
                )

            logger.info(
                "GitHub %s: page %d returned %d records",
                endpoint,
                page,
                len(response),
            )

            results.extend(response)

            if len(response) < self.per_page:
                return results

        raise RuntimeError(
            f"GitHub {endpoint} exceeded maximum "
            f"pagination limit ({self.max_pages} pages)"
        )

    def _make_event(
        self,
        event_id: str,
        user: dict | None,
        event_type: str,
        timestamp: str,
        metadata: dict,
    ) -> ActivityEvent:

        return ActivityEvent(
            event_id=event_id,
            user_id=self._user_id(user),
            source=Source.GITHUB,
            event_type=event_type,
            timestamp=self._parse_timestamp(timestamp),
            project_id=self.project_id,
            metadata={
                "repository": self.repository,
                **metadata,
            },
        )

    def fetch_commits(self) -> list[ActivityEvent]:
        """Extract repository commits."""

        records = self._get_paginated("commits")
        events = []

        for record in records:
            commit = record.get("commit") or {}

            commit_details = (
                commit.get("committer")
                or commit.get("author")
                or {}
            )

            timestamp = (
                commit_details.get("date")
                or record.get("created_at")
            )

            if not timestamp:
                logger.warning(
                    "Skipping commit without timestamp: %s",
                    record.get("sha"),
                )
                continue

            sha = record.get("sha")

            if not sha:
                logger.warning("Skipping commit without SHA")
                continue

            commit_author = (
                record.get("author")
                or record.get("committer")
            )

            message = commit.get("message") or ""

            events.append(
                self._make_event(
                    event_id=(
                        f"github:{self.repository}:commit:{sha}"
                    ),
                    user=commit_author,
                    event_type="github.commit.created",
                    timestamp=timestamp,
                    metadata={
                        "commit_sha": sha,
                        "message_length": len(message),
                    },
                )
            )

        return events

    def fetch_issues(self) -> list[ActivityEvent]:
        """Extract issues, excluding pull requests."""

        records = self._get_paginated(
            "issues",
            {"state": "all"},
        )

        events = []

        for issue in records:

            # GitHub's issues endpoint also returns PR records.
            if "pull_request" in issue:
                continue

            created_at = issue.get("created_at")
            issue_id = issue.get("id")

            if not created_at or issue_id is None:
                logger.warning("Skipping incomplete GitHub issue")
                continue

            labels = [
                label.get("name")
                for label in issue.get("labels", [])
                if isinstance(label, dict) and label.get("name")
            ]

            events.append(
                self._make_event(
                    event_id=(
                        f"github:{self.repository}:issue:"
                        f"{issue_id}:opened"
                    ),
                    user=issue.get("user"),
                    event_type="github.issue.opened",
                    timestamp=created_at,
                    metadata={
                        "issue_number": issue.get("number"),
                        "labels": labels,
                        "state": issue.get("state"),
                        "comments_count": issue.get("comments", 0),
                    },
                )
            )

        return events

    def fetch_pull_requests(self) -> list[ActivityEvent]:
        """Extract opened, merged and closed pull requests."""

        records = self._get_paginated(
            "pulls",
            {"state": "all"},
        )

        events = []

        for pull in records:

            pull_id = pull.get("id")
            created_at = pull.get("created_at")

            if pull_id is None or not created_at:
                logger.warning("Skipping incomplete pull request")
                continue

            base = pull.get("base") or {}
            head = pull.get("head") or {}

            metadata = {
                "pull_request_number": pull.get("number"),
                "source_branch": head.get("ref"),
                "target_branch": base.get("ref"),
                "state": pull.get("state"),
            }

            user = pull.get("user")

            events.append(
                self._make_event(
                    event_id=(
                        f"github:{self.repository}:pull:"
                        f"{pull_id}:opened"
                    ),
                    user=user,
                    event_type="github.pull_request.opened",
                    timestamp=created_at,
                    metadata=metadata,
                )
            )

            merged_at = pull.get("merged_at")
            closed_at = pull.get("closed_at")

            if merged_at:
                events.append(
                    self._make_event(
                        event_id=(
                            f"github:{self.repository}:pull:"
                            f"{pull_id}:merged"
                        ),
                        user=pull.get("merged_by") or user,
                        event_type="github.pull_request.merged",
                        timestamp=merged_at,
                        metadata=metadata,
                    )
                )

            elif closed_at:
                events.append(
                    self._make_event(
                        event_id=(
                            f"github:{self.repository}:pull:"
                            f"{pull_id}:closed"
                        ),
                        user=pull.get("closed_by") or user,
                        event_type="github.pull_request.closed",
                        timestamp=closed_at,
                        metadata=metadata,
                    )
                )

        return events

    def fetch_events(self) -> list[ActivityEvent]:
        """Extract and combine supported repository activities."""

        logger.info(
            "Starting GitHub extraction for %s",
            self.repository,
        )

        events = []

        events.extend(self.fetch_commits())
        events.extend(self.fetch_issues())
        events.extend(self.fetch_pull_requests())

        event_ids = [event.event_id for event in events]

        if len(event_ids) != len(set(event_ids)):
            raise ValueError("Duplicate GitHub event IDs detected")

        events.sort(key=lambda event: event.timestamp)

        logger.info(
            "GitHub extraction completed: %d events",
            len(events),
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
