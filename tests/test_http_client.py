
import unittest
import requests

from unittest.mock import Mock

from ingestion.common.http_client import (
    HttpJsonClient,
    ApiClientError,
)


class TestHttpJsonClient(unittest.TestCase):

    def setUp(self):
        self.session = Mock()
        self.sleep = Mock()

        self.client = HttpJsonClient(
            base_url="https://api.example.com",
            token="test-token",
            timeout=(3, 10),
            max_attempts=3,
            backoff_factor=0.5,
            session=self.session,
            sleep=self.sleep,
        )

    def make_response(self, status, data=None):
        response = Mock()
        response.status_code = status
        response.json.return_value = data

        if status >= 400:
            response.raise_for_status.side_effect = requests.HTTPError(
                f"HTTP {status}"
            )
        else:
            response.raise_for_status.return_value = None

        return response

    def test_successful_request(self):
        self.session.get.return_value = self.make_response(
            200,
            {"events": []},
        )

        result = self.client.get_json("/events")

        self.assertEqual(result, {"events": []})

    def test_request_uses_timeout(self):
        self.session.get.return_value = self.make_response(200, {})

        self.client.get_json("/events")

        self.assertEqual(
            self.session.get.call_args.kwargs["timeout"],
            (3, 10),
        )

    def test_bearer_token_header(self):
        self.assertEqual(
            self.client.headers["Authorization"],
            "Bearer test-token",
        )

    def test_connection_retry(self):
        self.session.get.side_effect = [
            requests.ConnectionError("Connection failed"),
            self.make_response(200, {"success": True}),
        ]

        result = self.client.get_json("/events")

        self.assertEqual(result, {"success": True})
        self.assertEqual(self.session.get.call_count, 2)

    def test_server_error_retry(self):
        self.session.get.side_effect = [
            self.make_response(503),
            self.make_response(200, {"success": True}),
        ]

        result = self.client.get_json("/events")

        self.assertEqual(result, {"success": True})
        self.assertEqual(self.session.get.call_count, 2)

    def test_unauthorized_not_retried(self):
        self.session.get.return_value = self.make_response(401)

        with self.assertRaises(ApiClientError):
            self.client.get_json("/events")

        self.assertEqual(self.session.get.call_count, 1)

    def test_invalid_json_rejected(self):
        response = self.make_response(200)
        response.json.side_effect = ValueError("Invalid JSON")

        self.session.get.return_value = response

        with self.assertRaises(ApiClientError):
            self.client.get_json("/events")

    def test_retries_exhausted(self):
        self.session.get.side_effect = requests.Timeout(
            "Request timed out"
        )

        with self.assertRaises(ApiClientError):
            self.client.get_json("/events")

        self.assertEqual(self.session.get.call_count, 3)

    def test_invalid_max_attempts(self):
        with self.assertRaises(ValueError):
            HttpJsonClient(
                base_url="https://api.example.com",
                max_attempts=0,
            )

    def test_session_closes(self):
        self.client.close()
        self.session.close.assert_called_once()

    def test_basic_auth_passed_to_request(self):
        session = Mock()
        session.get.return_value = self.make_response(
            200,
            {"issues": []},
        )

        client = HttpJsonClient(
            base_url="https://example.atlassian.net",
            auth=("developer@example.com", "test-api-token"),
            session=session,
        )

        try:
            client.get_json("rest/api/3/search/jql")

            self.assertEqual(
                session.get.call_args.kwargs["auth"],
                ("developer@example.com", "test-api-token"),
            )
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
