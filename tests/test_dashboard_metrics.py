import unittest

import pandas as pd

from dashboard.metrics import (
    calculate_sessions,
    calculate_interruption_proxies,
    calculate_task_switches,
    calculate_context_switches,
    calculate_session_gaps,
    calculate_developer_session_summary,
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

        self.assertEqual(len(sessions), 2)
        self.assertEqual(sessions.iloc[0]["event_count"], 2)
        self.assertEqual(sessions.iloc[1]["event_count"], 1)

    def test_elapsed_span_is_not_recorded_duration(self):
        sessions = calculate_sessions(self.events)
        self.assertAlmostEqual(
            sessions.iloc[0]["elapsed_span_minutes"], 30
        )
        self.assertEqual(
            sessions.iloc[0]["recorded_duration_seconds"], 60
        )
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

        self.assertEqual(len(interruptions), 1)
        self.assertAlmostEqual(
            interruptions.iloc[0]["gap_minutes"], 31
        )

    def test_task_switch_detection(self):
        switches = calculate_task_switches(self.events)

        self.assertFalse(switches.iloc[0]["source_switch"])
        self.assertFalse(switches.iloc[0]["project_switch"])

        self.assertTrue(switches.iloc[1]["source_switch"])
        self.assertFalse(switches.iloc[1]["project_switch"])

        self.assertTrue(switches.iloc[2]["source_switch"])
        self.assertTrue(switches.iloc[2]["project_switch"])

    def test_context_switches_within_sessions(self):
        events = self.events.copy()
        events["event_type"] = [
            "code_push",
            "message_sent",
            "code_review",
        ]

        switches = calculate_context_switches(events)

        # First event in each session has no previous event.
        self.assertFalse(switches.iloc[0]["context_switch"])
        self.assertFalse(switches.iloc[2]["context_switch"])

        # Second event changes source and event type.
        self.assertTrue(switches.iloc[1]["source_switch"])
        self.assertTrue(switches.iloc[1]["event_type_switch"])
        self.assertTrue(switches.iloc[1]["context_switch"])

    def test_session_gap_calculation(self):
        sessions = calculate_sessions(self.events)
        gaps = calculate_session_gaps(sessions)

        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps.iloc[0]["user_id"], "dev-a")
        self.assertAlmostEqual(
            gaps.iloc[0]["gap_minutes"], 31
        )

    def test_developer_session_summary(self):
        sessions = calculate_sessions(self.events)
        gaps = calculate_session_gaps(sessions)

        events = self.events.copy()
        events["event_type"] = [
            "code_push",
            "message_sent",
            "code_review",
        ]

        switches = calculate_context_switches(events)

        summary = calculate_developer_session_summary(
            sessions,
            session_gaps=gaps,
            context_switches=switches,
        )

        self.assertEqual(len(summary), 1)
        self.assertEqual(summary.iloc[0]["total_sessions"], 2)
        self.assertEqual(summary.iloc[0]["total_events"], 3)

        self.assertAlmostEqual(
            summary.iloc[0]["average_session_span_minutes"], 15
        )
        self.assertAlmostEqual(
            summary.iloc[0]["longest_session_span_minutes"], 30
        )

        self.assertEqual(
            summary.iloc[0]["recorded_duration_seconds"], 180
        )
        self.assertAlmostEqual(
            summary.iloc[0]["average_session_gap_minutes"], 31
        )
        self.assertEqual(
            summary.iloc[0]["context_switches"], 1
        )


if __name__ == "__main__":
    unittest.main()