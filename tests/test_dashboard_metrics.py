
import unittest

import pandas as pd

from dashboard.metrics import (
    calculate_sessions,
    calculate_interruption_proxies,
    calculate_task_switches,
)


class TestDashboardMetrics(unittest.TestCase):

    def setUp(self):
        self.events = pd.DataFrame([
            {
                "event_id": "e1",
                "user_id": "dev-a",
                "event_timestamp": "2026-12-25 09:00:00",
                "duration_seconds": 60,
                "project_id": "P1",
                "source": "github",
            },
            {
                "event_id": "e2",
                "user_id": "dev-a",
                "event_timestamp": "2026-12-25 09:30:00",
                "duration_seconds": None,
                "project_id": "P1",
                "source": "slack",
            },
            {
                "event_id": "e3",
                "user_id": "dev-a",
                "event_timestamp": "2026-12-25 10:01:00",
                "duration_seconds": 120,
                "project_id": "P2",
                "source": "vscode",
            },
        ])

    def test_session_calculation(self):
        sessions = calculate_sessions(self.events)

        # A gap greater than 30 minutes creates a new session.
        self.assertEqual(len(sessions), 2)

        self.assertEqual(
            sessions.iloc[0]["event_count"], 2
        )
        self.assertEqual(
            sessions.iloc[1]["event_count"], 1
        )

    def test_elapsed_span_is_not_recorded_duration(self):
        sessions = calculate_sessions(self.events)

        # First session runs from 09:00 to 09:30.
        self.assertAlmostEqual(
            sessions.iloc[0]["elapsed_span_minutes"], 30
        )

        # Recorded duration is a separate measurement.
        self.assertEqual(
            sessions.iloc[0]["recorded_duration_seconds"], 60
        )

        # Second session contains a recorded duration of 120 seconds.
        self.assertEqual(
            sessions.iloc[1]["recorded_duration_seconds"], 120
        )

    def test_missing_duration_is_not_treated_as_zero(self):
        events = self.events.copy()
        events["duration_seconds"] = None

        sessions = calculate_sessions(events)

        self.assertTrue(
            sessions["recorded_duration_seconds"].isna().all()
        )

    def test_interruption_proxy(self):
        interruptions = calculate_interruption_proxies(
            self.events,
            gap_minutes=30,
        )

        # Only the 31-minute gap should be detected.
        self.assertEqual(len(interruptions), 1)
        self.assertAlmostEqual(
            interruptions.iloc[0]["gap_minutes"], 31
        )

    def test_task_switch_detection(self):
        switches = calculate_task_switches(self.events)

        # First event has no previous event.
        self.assertFalse(
            switches.iloc[0]["source_switch"]
        )
        self.assertFalse(
            switches.iloc[0]["project_switch"]
        )

        # Second event changes source but not project.
        self.assertTrue(
            switches.iloc[1]["source_switch"]
        )
        self.assertFalse(
            switches.iloc[1]["project_switch"]
        )

        # Third event changes both source and project.
        self.assertTrue(
            switches.iloc[2]["source_switch"]
        )
        self.assertTrue(
            switches.iloc[2]["project_switch"]
        )


if __name__ == "__main__":
    unittest.main()
