
import os
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch

from ingestion.common.clickhouse_connection import (
    ClickHouseSettings,
    create_clickhouse_client,
)


class TestClickHouseConnection(unittest.TestCase):

    def valid_environment(self):
        return {
            "CLICKHOUSE_HOST": "localhost",
            "CLICKHOUSE_PORT": "8123",
            "CLICKHOUSE_USERNAME": "default",
            "CLICKHOUSE_PASSWORD": "",
            "CLICKHOUSE_DATABASE": "cognistream",
            "CLICKHOUSE_SECURE": "false",
        }

    def test_settings_loaded_from_environment(self):
        with patch.dict(os.environ, self.valid_environment(), clear=True):
            settings = ClickHouseSettings.from_env()

        self.assertEqual(settings.host, "localhost")
        self.assertEqual(settings.port, 8123)
        self.assertEqual(settings.database, "cognistream")
        self.assertFalse(settings.secure)

    def test_missing_configuration_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                ClickHouseSettings.from_env()

    def test_invalid_port_rejected(self):
        env = self.valid_environment()
        env["CLICKHOUSE_PORT"] = "70000"

        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(ValueError):
                ClickHouseSettings.from_env()

    def test_invalid_secure_value_rejected(self):
        env = self.valid_environment()
        env["CLICKHOUSE_SECURE"] = "maybe"

        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(ValueError):
                ClickHouseSettings.from_env()

    def test_invalid_database_identifier_rejected(self):
        with self.assertRaises(ValueError):
            ClickHouseSettings(
                host="localhost",
                port=8123,
                username="default",
                password="",
                database="cognistream; DROP TABLE users",
            )

    def test_client_factory_uses_configured_settings(self):
        settings = ClickHouseSettings(
            host="localhost",
            port=8123,
            username="default",
            password="test-password",
            database="cognistream",
            secure=False,
        )

        fake_module = ModuleType("clickhouse_connect")
        fake_module.get_client = Mock(return_value="fake-client")

        with patch.dict(sys.modules, {"clickhouse_connect": fake_module}):
            result = create_clickhouse_client(settings)

        self.assertEqual(result, "fake-client")

        fake_module.get_client.assert_called_once_with(
            interface="http",
            host="localhost",
            port=8123,
            username="default",
            password="test-password",
            database="cognistream",
            connect_timeout=10,
            send_receive_timeout=300,
        )

    def test_secure_connection_uses_https(self):
        settings = ClickHouseSettings(
            host="example.clickhouse.cloud",
            port=8443,
            username="default",
            password="test-password",
            database="cognistream",
            secure=True,
        )

        fake_module = ModuleType("clickhouse_connect")
        fake_module.get_client = Mock(return_value="secure-client")

        with patch.dict(sys.modules, {"clickhouse_connect": fake_module}):
            result = create_clickhouse_client(settings)

        self.assertEqual(result, "secure-client")
        self.assertEqual(
            fake_module.get_client.call_args.kwargs["interface"],
            "https",
        )

    def test_password_is_not_exposed_in_repr(self):
        settings = ClickHouseSettings(
            host="localhost",
            port=8123,
            username="default",
            password="secret-value",
        )

        self.assertNotIn("secret-value", repr(settings))


if __name__ == "__main__":
    unittest.main()
