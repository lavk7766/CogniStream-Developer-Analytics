from __future__ import annotations

import logging
import time

from typing import Any, Callable
from urllib.parse import urljoin

import requests

logger = logging.getLogger("cognistream.http")


class ApiClientError(Exception):
    """Raised when an API request cannot be completed."""


class HttpJsonClient:
    """Reusable HTTP GET client with timeout and retry support.

    HTTP 429 responses honor the server's Retry-After header when it contains
    a numeric delay. Other retryable failures retain exponential backoff.
    """

    RETRYABLE_STATUSES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float | tuple[float, float] = (3.05, 10),
        max_attempts: int = 3,
        backoff_factor: float = 0.5,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
        auth: tuple[str, str] | None = None,
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("base_url cannot be empty")
        if (
            not isinstance(max_attempts, int)
            or isinstance(max_attempts, bool)
            or max_attempts < 1
        ):
            raise ValueError("max_attempts must be positive")
        if backoff_factor < 0:
            raise ValueError("backoff_factor cannot be negative")
        if token and auth is not None:
            raise ValueError("Use either Bearer token or Basic auth, not both")
        if auth is not None:
            if (
                not isinstance(auth, tuple)
                or len(auth) != 2
                or not all(
                    isinstance(value, str) and value.strip()
                    for value in auth
                )
            ):
                raise ValueError("auth must contain a username and password/token")

        self.base_url = base_url.rstrip("/") + "/"
        self.token = token
        self.auth = auth
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.backoff_factor = backoff_factor
        self.session = session if session is not None else requests.Session()
        self.sleep = sleep
        self.headers = {"Accept": "application/json"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        url = urljoin(self.base_url, path.lstrip("/"))

        for attempt in range(1, self.max_attempts + 1):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    headers=self.headers,
                    timeout=self.timeout,
                    auth=self.auth,
                )
            except (requests.Timeout, requests.ConnectionError) as exc:
                if attempt == self.max_attempts:
                    raise ApiClientError(
                        f"API connection failed after {attempt} attempts"
                    ) from exc
                delay = self.backoff_factor * (2 ** (attempt - 1))
                logger.warning(
                    "API connection failed; retry %d/%d in %.2f seconds",
                    attempt,
                    self.max_attempts - 1,
                    delay,
                )
                self.sleep(delay)
                continue

            status = response.status_code
            if status in self.RETRYABLE_STATUSES:
                if attempt == self.max_attempts:
                    raise ApiClientError(
                        f"API returned retryable HTTP status {status} "
                        f"after {attempt} attempts"
                    )

                delay = self.backoff_factor * (2 ** (attempt - 1))
                if status == 429:
                    retry_after = getattr(response, "headers", {}).get("Retry-After")
                    if retry_after is not None:
                        try:
                            delay = max(0.0, float(retry_after))
                        except (TypeError, ValueError):
                            logger.warning(
                                "API returned an invalid Retry-After header; "
                                "using exponential backoff"
                            )
                logger.warning(
                    "API returned HTTP %d; retrying in %.2f seconds",
                    status,
                    delay,
                )
                self.sleep(delay)
                continue

            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                raise ApiClientError(
                    f"API request failed with HTTP status {status}"
                ) from exc

            try:
                return response.json()
            except ValueError as exc:
                raise ApiClientError("API returned invalid JSON") from exc

        raise ApiClientError("API request failed")

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "HttpJsonClient":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()
