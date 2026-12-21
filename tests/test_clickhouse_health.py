
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from ingestion.common.clickhouse_health import (
    check_clickhouse_connection,
)


class TestClickHouseHealth(unittest.TestCase):

    def setUp(self):
        self.client = MagicMock()
        self.client.ping.return_value = True
        self.client.query.return_value = SimpleNamespace(
            result_rows=[("25.1.1", "cognistream")]
        )

    def test_successful_connection(self):
        result = check_clickhouse_connection(self.client)

        self.assertEqual(
            result,
            {
                "status": "success",
                "server_version": "25.1.1",
                "database": "cognistream",
            },
        )

    def test_ping_failure_rejected(self):
        self.client.ping.return_value = False

        with self.assertRaises(ConnectionError):
            check_clickhouse_connection(self.client)

        self.client.query.assert_not_called()

    def test_query_failure_propagated(self):
        self.client.query.side_effect = RuntimeError(
            "Query failed"
        )

        with self.assertRaisesRegex(RuntimeError, "Query failed"):
            check_clickhouse_connection(self.client)

    def test_empty_query_result_rejected(self):
        self.client.query.return_value = SimpleNamespace(
            result_rows=[]
        )

        with self.assertRaises(RuntimeError):
            check_clickhouse_connection(self.client)

    def test_invalid_timeout_rejected(self):
        with self.assertRaises(ValueError):
            check_clickhouse_connection(
                self.client,
                timeout=0,
            )

        self.client.ping.assert_not_called()


if __name__ == "__main__":
    unittest.main()
