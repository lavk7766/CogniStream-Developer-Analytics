import json
import tempfile
import unittest
from pathlib import Path
from ingestion.insert_clickhouse_batch import load_clickhouse_batch
import unittest
from unittest.mock import Mock, patch

from ingestion.clickhouse_tasks import (
    check_database_readiness,
    validate_clickhouse_database,
    run_database_load_task,
    run_post_load_validation_task,
)

class TestClickHouseReadiness(unittest.TestCase):

    def test_readiness_success(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[("25.8.33.6",)]),
            Mock(result_rows=[(1,)]),
            Mock(result_rows=[(1,)]),
        ]

        result = check_database_readiness(client)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["database"], "cognistream")
        self.assertEqual(len(result["required_tables"]), 2)

    def test_readiness_fails_when_table_missing(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[("25.8.33.6",)]),
            Mock(result_rows=[(1,)]),
            Mock(result_rows=[(0,)]),
        ]

        with self.assertRaises(RuntimeError):
            check_database_readiness(client)


class TestClickHouseDatabaseValidation(unittest.TestCase):

    def test_validation_success(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
        ]

        result = validate_clickhouse_database(client)

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["raw_count"], 79)
        self.assertEqual(result["processed_count"], 79)

    def test_validation_fails_on_duplicate_ids(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(1,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
        ]

        with self.assertRaises(RuntimeError):
            validate_clickhouse_database(client)

    def test_validation_fails_on_missing_processed_events(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(78,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(1,)]),
            Mock(result_rows=[(0,)]),
        ]

        with self.assertRaises(RuntimeError):
            validate_clickhouse_database(client)


class TestClickHouseBatchLoader(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.raw_file = Path(self.temp_dir.name) / "raw.json"
        self.processed_file = Path(self.temp_dir.name) / "processed.json"

        event = {
            "event_id": "event-001",
            "user_id": "user-001",
            "project_id": "project-001",
            "source": "github",
            "event_type": "github.push",
            "timestamp": "2026-12-26T10:00:00Z",
            "metadata": {"branch": "main"},
        }

        raw_records = [{
            "source": "github",
            "raw_payload": json.dumps(event),
        }]

        processed_records = [{
            "event_id": "event-001",
            "user_id": "user-001",
            "project_id": "project-001",
            "source": "github",
            "event_type": "github.push",
            "event_timestamp": "2026-12-26T10:00:00Z",
            "duration_seconds": None,
            "metadata": json.dumps({"branch": "main"}),
        }]

        self.raw_file.write_text(json.dumps({
            "table": "cognistream.raw_events",
            "total_count": 1,
            "records": raw_records,
        }), encoding="utf-8")

        self.processed_file.write_text(json.dumps({
            "table": "cognistream.processed_events",
            "total_count": 1,
            "records": processed_records,
        }), encoding="utf-8")

    def test_dry_run_does_not_insert_records(self):
        client = Mock()
        client.query.side_effect = [
            Mock(result_rows=[]),
            Mock(result_rows=[]),
        ]

        result = load_clickhouse_batch(
            client,
            raw_file=self.raw_file,
            processed_file=self.processed_file,
        )

        self.assertEqual(result["status"], "dry_run")
        self.assertFalse(result["executed"])
        self.assertEqual(result["new_raw_records"], 1)
        self.assertEqual(result["new_processed_records"], 1)
        client.insert.assert_not_called()

    def test_execute_inserts_missing_records(self):
        client = Mock()
        client.query.side_effect = [
            Mock(result_rows=[]),
            Mock(result_rows=[]),
            Mock(result_rows=[(1,)]),
            Mock(result_rows=[(1,)]),
        ]

        result = load_clickhouse_batch(
            client,
            execute=True,
            raw_file=self.raw_file,
            processed_file=self.processed_file,
        )

        self.assertEqual(result["status"], "success")
        self.assertTrue(result["executed"])
        self.assertEqual(result["inserted_raw_records"], 1)
        self.assertEqual(result["inserted_processed_records"], 1)
        self.assertEqual(client.insert.call_count, 2)

    def test_existing_records_are_skipped(self):
        client = Mock()
        client.query.side_effect = [
            Mock(result_rows=[("event-001",)]),
            Mock(result_rows=[("event-001",)]),
        ]

        result = load_clickhouse_batch(
            client,
            raw_file=self.raw_file,
            processed_file=self.processed_file,
        )

        self.assertEqual(result["new_raw_records"], 0)
        self.assertEqual(result["new_processed_records"], 0)
        client.insert.assert_not_called()
class TestClickHouseAirflowTasks(unittest.TestCase):

    def test_database_load_task(self):
        client = Mock()

        expected_result = {
            "status": "success",
            "executed": True,
            "raw_table_total": 79,
            "processed_table_total": 79,
        }

        with patch(
            "ingestion.insert_clickhouse_batch.load_clickhouse_batch",
            return_value=expected_result,
        ) as mock_loader:

            result = run_database_load_task(
                client,
                execute=True,
            )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["task_name"], "run_database_load_task")
        self.assertTrue(result["executed"])
        mock_loader.assert_called_once_with(client, execute=True)

    def test_post_load_validation_success(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
        ]

        load_result = {
            "executed": True,
            "raw_table_total": 79,
            "processed_table_total": 79,
        }

        result = run_post_load_validation_task(
            client,
            load_result,
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["raw_count"], 79)
        self.assertEqual(result["processed_count"], 79)
        self.assertTrue(result["row_counts_verified"])
        self.assertEqual(
            result["task_name"],
            "run_post_load_validation_task",
        )

    def test_post_load_validation_fails_for_dry_run(self):
        client = Mock()

        load_result = {
            "executed": False,
            "raw_table_total": 79,
            "processed_table_total": 79,
        }

        with self.assertRaises(RuntimeError):
            run_post_load_validation_task(
                client,
                load_result,
            )

        client.query.assert_not_called()

    def test_post_load_validation_fails_on_row_count_mismatch(self):
        client = Mock()

        client.query.side_effect = [
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(79,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
            Mock(result_rows=[(0,)]),
        ]

        load_result = {
            "executed": True,
            "raw_table_total": 80,
            "processed_table_total": 79,
        }

        with self.assertRaises(RuntimeError):
            run_post_load_validation_task(
                client,
                load_result,
            )


if __name__ == "__main__":
    unittest.main()
