
import unittest

from ingestion.github.client import GitHubRepositoryClient


class FakeHttpClient:

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get_json(self, path, params=None):
        self.calls.append((path, params))

        endpoint = path.split("/")[-1]
        page = params["page"]

        return self.responses.get((endpoint, page), [])


class TestGitHubRepositoryClient(unittest.TestCase):

    def setUp(self):

        self.fake_http = FakeHttpClient({
            ("commits", 1): [
                {
                    "sha": "abc123",
                    "commit": {
                        "message": "Add ingestion module",
                        "committer": {
                            "date": "2026-12-18T10:00:00Z"
                        },
                    },
                    "author": {"login": "developer_a"},
                }
            ],
            ("issues", 1): [
                {
                    "id": 101,
                    "number": 12,
                    "created_at": "2026-12-18T10:10:00Z",
                    "user": {"login": "developer_b"},
                    "labels": [{"name": "bug"}],
                    "comments": 2,
                    "state": "open",
                },
                {
                    "id": 102,
                    "number": 13,
                    "created_at": "2026-12-18T10:15:00Z",
                    "user": {"login": "developer_b"},
                    "pull_request": {
                        "url": "https://api.github.com/example"
                    },
                }
            ],
            ("pulls", 1): [
                {
                    "id": 201,
                    "number": 15,
                    "created_at": "2026-12-18T10:20:00Z",
                    "merged_at": "2026-12-18T11:00:00Z",
                    "closed_at": "2026-12-18T11:00:00Z",
                    "user": {"login": "developer_a"},
                    "merged_by": {"login": "developer_b"},
                    "state": "closed",
                    "head": {"ref": "feature/api"},
                    "base": {"ref": "develop"},
                }
            ]
        })

        self.client = GitHubRepositoryClient(
            owner="example",
            repo="cognistream",
            project_id="COGNI-CORE",
            http_client=self.fake_http,
            per_page=100,
        )

    def test_fetch_commits(self):
        events = self.client.fetch_commits()

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0].event_type,
            "github.commit.created",
        )
        self.assertEqual(events[0].user_id, "developer_a")

    def test_fetch_issues_excludes_pull_requests(self):
        events = self.client.fetch_issues()

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0].event_type,
            "github.issue.opened",
        )
        self.assertEqual(events[0].metadata["issue_number"], 12)

    def test_fetch_pull_request_opened_and_merged(self):
        events = self.client.fetch_pull_requests()

        self.assertEqual(len(events), 2)

        event_types = {event.event_type for event in events}

        self.assertIn(
            "github.pull_request.opened",
            event_types,
        )

        self.assertIn(
            "github.pull_request.merged",
            event_types,
        )

    def test_user_mapping(self):
        self.client.user_mapping = {
            "developer_a": "dev_001"
        }

        events = self.client.fetch_commits()

        self.assertEqual(events[0].user_id, "dev_001")

    def test_repository_normalization(self):
        self.assertEqual(
            self.client.repository,
            "example/cognistream",
        )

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

    def test_invalid_page_size(self):
        with self.assertRaises(ValueError):
            GitHubRepositoryClient(
                owner="example",
                repo="cognistream",
                per_page=101,
            )


if __name__ == "__main__":
    unittest.main()
