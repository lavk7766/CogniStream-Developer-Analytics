
"""Environment-based ClickHouse connection configuration."""

import os
import re
from dataclasses import dataclass, field


IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True, slots=True)
class ClickHouseSettings:
    host: str
    port: int
    username: str
    password: str = field(repr=False)
    database: str = "cognistream"
    secure: bool = False
    connect_timeout: int = 10
    send_receive_timeout: int = 300

    def __post_init__(self):
        if not self.host.strip():
            raise ValueError("ClickHouse host is required.")

        if not self.username.strip():
            raise ValueError("ClickHouse username is required.")

        if not 1 <= self.port <= 65535:
            raise ValueError("ClickHouse port must be between 1 and 65535.")

        if not IDENTIFIER_PATTERN.fullmatch(self.database):
            raise ValueError("Invalid ClickHouse database identifier.")

        if not isinstance(self.secure, bool):
            raise ValueError("secure must be a boolean.")

        if self.connect_timeout <= 0 or self.send_receive_timeout <= 0:
            raise ValueError("Connection timeouts must be positive.")

    @classmethod
    def from_env(cls) -> "ClickHouseSettings":
        env = os.environ

        required = (
            "CLICKHOUSE_HOST",
            "CLICKHOUSE_PORT",
            "CLICKHOUSE_USERNAME",
            "CLICKHOUSE_SECURE",
        )

        missing = [key for key in required if not env.get(key)]

        if missing:
            raise RuntimeError(
                "Missing ClickHouse environment variables: "
                + ", ".join(missing)
            )

        try:
            port = int(env["CLICKHOUSE_PORT"])
            connect_timeout = int(
                env.get("CLICKHOUSE_CONNECT_TIMEOUT", "10")
            )
            receive_timeout = int(
                env.get("CLICKHOUSE_SEND_RECEIVE_TIMEOUT", "300")
            )
        except ValueError as exc:
            raise ValueError(
                "ClickHouse port and timeout values must be integers."
            ) from exc

        secure_value = env["CLICKHOUSE_SECURE"].strip().lower()

        if secure_value not in {"true", "false"}:
            raise ValueError(
                "CLICKHOUSE_SECURE must be true or false."
            )

        return cls(
            host=env["CLICKHOUSE_HOST"].strip(),
            port=port,
            username=env["CLICKHOUSE_USERNAME"].strip(),
            password=env.get("CLICKHOUSE_PASSWORD", ""),
            database=env.get("CLICKHOUSE_DATABASE", "cognistream").strip(),
            secure=secure_value == "true",
            connect_timeout=connect_timeout,
            send_receive_timeout=receive_timeout,
        )


def create_clickhouse_client(settings=None):
    """
    Create a ClickHouse Connect client.

    No connection is attempted merely by importing this module.
    """
    if settings is None:
        settings = ClickHouseSettings.from_env()

    try:
        import clickhouse_connect
    except ImportError as exc:
        raise RuntimeError(
            "Install clickhouse-connect using "
            "'python -m pip install clickhouse-connect'."
        ) from exc

    return clickhouse_connect.get_client(
        interface="https" if settings.secure else "http",
        host=settings.host,
        port=settings.port,
        username=settings.username,
        password=settings.password,
        database=settings.database,
        connect_timeout=settings.connect_timeout,
        send_receive_timeout=settings.send_receive_timeout,
    )
