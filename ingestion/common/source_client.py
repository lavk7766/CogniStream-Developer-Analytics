
from __future__ import annotations

import logging

from typing import Any, Protocol, Sequence

from ingestion.common.schema import ActivityEvent, Source


logger = logging.getLogger("cognistream.source_client")


class EventSourceClient(Protocol):
    """Interface that all source clients must implement."""

    source: Source

    def fetch_page(
        self,
        page: int,
        per_page: int,
    ) -> dict[str, Any]:
        ...


class MockEventSourceClient:
    """Paginated mock API client for a developer activity source."""

    def __init__(
        self,
        source: Source | str,
        events: Sequence[ActivityEvent],
    ) -> None:
        self.source = Source(source)
        self.events = list(events)

        for event in self.events:
            if event.source != self.source:
                raise ValueError(
                    f"Event source mismatch: expected "
                    f"{self.source.value}, got {event.source.value}"
                )

    def fetch_page(
        self,
        page: int = 1,
        per_page: int = 100,
    ) -> dict[str, Any]:
        """Return one page of normalized mock API events."""

        if page < 1 or per_page < 1:
            raise ValueError(
                "page and per_page must be positive"
            )

        start = (page - 1) * per_page
        end = start + per_page

        return {
            "source": self.source.value,
            "page": page,
            "per_page": per_page,
            "total_count": len(self.events),
            "has_next_page": end < len(self.events),
            "events": [
                event.to_dict()
                for event in self.events[start:end]
            ],
        }


def extract_all_events(
    client: EventSourceClient,
    per_page: int = 100,
    max_pages: int = 1000,
) -> list[ActivityEvent]:
    """Extract and normalize every page from a source client."""

    if per_page < 1 or max_pages < 1:
        raise ValueError(
            "per_page and max_pages must be positive"
        )

    collected: list[ActivityEvent] = []
    expected_total: int | None = None

    page = 1

    while page <= max_pages:

        logger.info(
            "Fetching %s page %d",
            client.source.value,
            page,
        )

        response = client.fetch_page(
            page=page,
            per_page=per_page,
        )

        if not isinstance(response, dict):
            raise ValueError("API response must be a dictionary")

        if response.get("source") != client.source.value:
            raise ValueError("API response source mismatch")

        if response.get("page") != page:
            raise ValueError("Unexpected page number in response")

        if response.get("per_page") != per_page:
            raise ValueError("Page size mismatch")

        total_count = response.get("total_count")
        events = response.get("events")
        has_next_page = response.get("has_next_page")

        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise ValueError("Invalid total_count")

        if expected_total is None:
            expected_total = total_count
        elif expected_total != total_count:
            raise ValueError("Total count changed between pages")

        if not isinstance(events, list):
            raise ValueError("Response events must be a list")

        if not isinstance(has_next_page, bool):
            raise ValueError("has_next_page must be a boolean")

        expected_next = page * per_page < total_count

        if has_next_page != expected_next:
            raise ValueError("Pagination metadata is inconsistent")

        for raw_event in events:
            if not isinstance(raw_event, dict):
                raise ValueError("Invalid event record")

            event = ActivityEvent.from_dict(raw_event)

            if event.source != client.source:
                raise ValueError("Event source mismatch")

            collected.append(event)

        if len(collected) > total_count:
            raise ValueError("Received more events than expected")

        logger.info(
            "%s page %d: received %d events",
            client.source.value,
            page,
            len(events),
        )

        if not has_next_page:
            break

        if not events:
            raise ValueError("Empty page returned while more pages remain")

        page += 1

    else:
        raise RuntimeError("Maximum page limit exceeded")

    if len(collected) != expected_total:
        raise ValueError(
            f"Extraction count mismatch: expected {expected_total}, "
            f"received {len(collected)}"
        )

    logger.info(
        "%s extraction completed: %d events",
        client.source.value,
        len(collected),
    )

    return sorted(
        collected,
        key=lambda event: event.timestamp,
    )
