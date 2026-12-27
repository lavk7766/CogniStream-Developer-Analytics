import unittest

from ingestion.common.http_client import HttpJsonClient


class FakeResponse:
    def __init__(self, status_code, payload, headers=None):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise AssertionError("Unexpected raise_for_status call")

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        return self.responses.pop(0)

    def close(self):
        pass


class TestHttpClientRetryAfter(unittest.TestCase):
    def test_429_honors_numeric_retry_after(self):
        session = FakeSession([
            FakeResponse(429, {}, {"Retry-After": "7"}),
            FakeResponse(200, {"ok": True}),
        ])
        sleeps = []
        client = HttpJsonClient(
            base_url="https://slack.com/api/",
            token="test-token",
            session=session,
            sleep=sleeps.append,
            max_attempts=2,
        )
        self.assertEqual(client.get_json("conversations.history"), {"ok": True})
        self.assertEqual(sleeps, [7.0])
        self.assertEqual(session.calls, 2)

    def test_invalid_retry_after_uses_exponential_backoff(self):
        session = FakeSession([
            FakeResponse(429, {}, {"Retry-After": "later"}),
            FakeResponse(200, {"ok": True}),
        ])
        sleeps = []
        client = HttpJsonClient(
            base_url="https://slack.com/api/",
            session=session,
            sleep=sleeps.append,
            max_attempts=2,
            backoff_factor=0.5,
        )
        self.assertEqual(client.get_json("conversations.history"), {"ok": True})
        self.assertEqual(sleeps, [0.5])


if __name__ == "__main__":
    unittest.main()
