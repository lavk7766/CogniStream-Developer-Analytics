
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Source(str, Enum):
    """Supported developer activity sources."""

    GITHUB = "github"
    SLACK = "slack"
    VSCODE = "vscode"


@dataclass(frozen=True, slots=True)
class ActivityEvent:
    """Standard event structure shared by all ingestion sources."""

    event_id: str
    user_id: str
    source: Source | str
    event_type: str
    timestamp: datetime
    project_id: str | None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Validate required text fields.
        required_fields = {
            "event_id": self.event_id,
            "user_id": self.user_id,
            "event_type": self.event_type,
        }

        for name, value in required_fields.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")

        # Project ID is optional, but must be a non-empty string
        # when supplied.
        if self.project_id is not None:
            if (
                not isinstance(self.project_id, str)
                or not self.project_id.strip()
            ):
                raise ValueError(
                    "project_id must be a non-empty string or None"
                )

        # Validate the event source.
        try:
            normalized_source = Source(self.source)
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Unsupported source: {self.source}"
            ) from exc

        object.__setattr__(self, "source", normalized_source)

        # Require a timezone-aware timestamp.
        if not isinstance(self.timestamp, datetime):
            raise TypeError("timestamp must be a datetime object")

        if (
            self.timestamp.tzinfo is None
            or self.timestamp.utcoffset() is None
        ):
            raise ValueError("timestamp must include timezone information")

        # Normalize all event timestamps to UTC.
        object.__setattr__(
            self,
            "timestamp",
            self.timestamp.astimezone(timezone.utc)
        )

        # Metadata must be a dictionary.
        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary")

        object.__setattr__(self, "metadata", dict(self.metadata))

    def to_dict(self) -> dict[str, Any]:
        """Convert event into a JSON-compatible dictionary."""

        return {
            "event_id": self.event_id,
            "user_id": self.user_id,
            "source": self.source.value,
            "event_type": self.event_type,
            "timestamp": (
                self.timestamp.isoformat().replace("+00:00", "Z")
            ),
            "project_id": self.project_id,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ActivityEvent":
        """Create an event from a normalized dictionary."""

        timestamp_value = data["timestamp"]

        if not isinstance(timestamp_value, str):
            raise TypeError("timestamp must be a string")

        parsed_timestamp = datetime.fromisoformat(
            timestamp_value.replace("Z", "+00:00")
        )

        return cls(
            event_id=data["event_id"],
            user_id=data["user_id"],
            source=data["source"],
            event_type=data["event_type"],
            timestamp=parsed_timestamp,
            project_id=data["project_id"],
            metadata=data.get("metadata", {}),
        )
