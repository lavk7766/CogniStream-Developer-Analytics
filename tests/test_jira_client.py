
import unittest

from ingestion.jira.client import JiraCloudClient


class FakeJiraHttpClient:

    def __init__(self):
        self.calls = []

        self.issue_1 = {
            "id": "1001",
            "key": "COG-1",
            "fields": {
                "created": "2026-12-18T09:00:00.000+0000",
                "creator": {"accountId": "account-a"},
                "issuetype": {"name": "Bug"},
                "priority": {"name": "High"},
                "status": {"name": "To Do"},
                "assignee": {"accountId": "account-b"},
                "labels": ["backend"],
            },
        }

        self.issue_2 = {
            "id": "1002",
            "key": "COG-2",
            "fields": {
                "created": "2026-12-18T10:00:00.000+0000",
                "creator": {"accountId": "account-b"},
                "issuetype": {"name": "Task"},
                "priority": {"name": "Medium"},
                "status": {"name": "In Progress"},
                "assignee": None,
                "labels": [],
            },
        }

    def get_json(self, path, params=None):

        params = params or {}
        self.calls.append((path, params.copy()))

        if path.endswith("/search/jql"):

            if params.get("nextPageToken") == "next-page":
                return {
                    "issues": [self.issue_2],
                    "isLast": True,
                }

            return {
                "issues": [self.issue_1],
                "nextPageToken": "next-page",
                "isLast": False,
            }

        if path.endswith("/COG-1/changelog"):

            return {
                "startAt": 0,
                "maxResults": 100,
                "total": 1,
                "isLast": True,
                "values": [
                    {
                        "id": "history-1",
                        "created": "2026-12-18T09:30:00.000+0000",
                        "author": {"accountId": "account-a"},
                        "items": [
                            {
                                "field": "status",
                                "fromString": "To Do",
                                "toString": "In Progress",
                            },
                            {
                                "field": "assignee",
                                "fromString": "Developer A",
                                "toString": "Developer B",
                            },
                            {
                                "field": "priority",
                                "fromString": "Medium",
                                "toString": "High",
                            },
                        ],
                    }
                ],
            }

        if path.endswith("/changelog"):
            return {
                "startAt": 0,
                "maxResults": 100,
                "total": 0,
                "isLast": True,
                "values": [],
            }

        if path.endswith("/COG-1/worklog"):
            return {
                "startAt": 0,
                "maxResults": 100,
                "total": 1,
                "worklogs": [
                    {
                        "id": "worklog-1",
                        "started": "2026-12-18T09:45:00.000+0000",
                        "author": {"accountId": "account-b"},
                        "timeSpentSeconds": 1800,
                    }
                ],
            }

        if path.endswith("/worklog"):
            return {
                "startAt": 0,
                "maxResults": 100,
                "total": 0,
                "worklogs": [],
            }

        raise ValueError(f"Unexpected endpoint: {path}")


class TestJiraCloudClient(unittest.TestCase):

    def setUp(self):
        self.fake_http = FakeJiraHttpClient()

        self.client = JiraCloudClient(
            base_url="https://example.atlassian.net",
            project_key="COG",
            project_id="COGNI-CORE",
            http_client=self.fake_http,
            per_page=100,
            user_mapping={
                "account-a": "dev_001",
                "account-b": "dev_002",
            },
        )

    def test_search_issues(self):
        issues = self.client.search_issues()

        self.assertEqual(len(issues), 2)
        self.assertEqual(issues[0]["key"], "COG-1")

    def test_search_uses_next_page_token(self):
        self.client.search_issues()

        search_calls = [
            call for call in self.fake_http.calls
            if call[0].endswith("/search/jql")
        ]

        self.assertEqual(len(search_calls), 2)

        self.assertEqual(
            search_calls[1][1]["nextPageToken"],
            "next-page",
        )

    def test_issue_created_event(self):
        event = self.client.normalize_issue(
            self.fake_http.issue_1
        )

        self.assertEqual(
            event.event_type,
            "jira.issue.created",
        )

        self.assertEqual(event.source.value, "jira")
        self.assertEqual(event.user_id, "dev_001")
        self.assertEqual(event.metadata["issue_key"], "COG-1")

    def test_status_change_event(self):
        events = self.client.fetch_changelogs(
            self.fake_http.issue_1
        )

        status_events = [
            event for event in events
            if event.event_type == "jira.issue.status_changed"
        ]

        self.assertEqual(len(status_events), 1)

        self.assertEqual(
            status_events[0].metadata["from_status"],
            "To Do",
        )

        self.assertEqual(
            status_events[0].metadata["to_status"],
            "In Progress",
        )

    def test_assignment_event(self):
        events = self.client.fetch_changelogs(
            self.fake_http.issue_1
        )

        assignment_events = [
            event for event in events
            if event.event_type == "jira.issue.assigned"
        ]

        self.assertEqual(len(assignment_events), 1)
        self.assertEqual(
            assignment_events[0].user_id,
            "dev_001",
        )

    def test_general_update_event(self):
        events = self.client.fetch_changelogs(
            self.fake_http.issue_1
        )

        update_events = [
            event for event in events
            if event.event_type == "jira.issue.updated"
        ]

        self.assertEqual(len(update_events), 1)

        self.assertIn(
            "priority",
            update_events[0].metadata["changed_fields"],
        )

    def test_worklog_event(self):
        events = self.client.fetch_worklogs(
            self.fake_http.issue_1
        )

        self.assertEqual(len(events), 1)

        self.assertEqual(
            events[0].event_type,
            "jira.worklog.logged",
        )

        self.assertEqual(events[0].user_id, "dev_002")

        self.assertEqual(
            events[0].metadata["time_spent_seconds"],
            1800,
        )

    def test_user_mapping(self):
        event = self.client.normalize_issue(
            self.fake_http.issue_2
        )

        self.assertEqual(event.user_id, "dev_002")

    def test_combined_events_are_sorted(self):
        events = self.client.fetch_events()

        timestamps = [
            event.timestamp for event in events
        ]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_combined_event_ids_are_unique(self):
        events = self.client.fetch_events()

        ids = [event.event_id for event in events]

        self.assertEqual(len(ids), len(set(ids)))

    def test_invalid_project_key(self):
        with self.assertRaises(ValueError):
            JiraCloudClient(
                base_url="https://example.atlassian.net",
                project_key="Invalid Project!",
                http_client=self.fake_http,
            )

    def test_invalid_page_size(self):
        with self.assertRaises(ValueError):
            JiraCloudClient(
                base_url="https://example.atlassian.net",
                project_key="COG",
                per_page=101,
                http_client=self.fake_http,
            )


if __name__ == "__main__":
    unittest.main()
