"""Tests for configurable ClickHouse batch export and loading."""

import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

from ingestion.runner import run_ingestion
from ingestion.export_clickhouse_batch import export_clickhouse_batch
from ingestion.insert_clickhouse_batch import main as loader_main


class TestClickHouseBatchExporter(unittest.TestCase):

    def test_custom_input_and_output_directory(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            root = Path(temp_dir)

            input_file = root / "custom_events.json"
            output_dir = root / "custom_exports"

            run_ingestion(
                count_per_source=1,
                seed=43,
                output_path=input_file,
            )

            result = export_clickhouse_batch(
                input_file=input_file,
                output_dir=output_dir,
            )

            self.assertEqual(result["status"], "success")
            self.assertEqual(result["total_count"], 3)
            self.assertEqual(result["raw_count"], 3)
            self.assertEqual(result["processed_count"], 3)

            raw_file = output_dir / "clickhouse_raw_records.json"
            processed_file = (
                output_dir / "clickhouse_processed_records.json"
            )

            self.assertTrue(raw_file.exists())
            self.assertTrue(processed_file.exists())

            raw = json.loads(
                raw_file.read_text(encoding="utf-8")
            )

            processed = json.loads(
                processed_file.read_text(encoding="utf-8")
            )

            raw_ids = {
                json.loads(record["raw_payload"])["event_id"]
                for record in raw["records"]
            }

            processed_ids = {
                record["event_id"]
                for record in processed["records"]
            }

            self.assertEqual(raw_ids, processed_ids)
            self.assertEqual(len(raw_ids), 3)

    def test_missing_input_file(self):

        with tempfile.TemporaryDirectory() as temp_dir:

            root = Path(temp_dir)

            with self.assertRaises(FileNotFoundError):

                export_clickhouse_batch(
                    input_file=root / "missing.json",
                    output_dir=root / "exports",
                )


class TestClickHouseLoaderEntryPoint(unittest.TestCase):

    @patch("ingestion.insert_clickhouse_batch.load_dotenv")
    @patch("ingestion.insert_clickhouse_batch.load_clickhouse_batch")
    @patch("ingestion.insert_clickhouse_batch.clickhouse_connect.get_client")
    def test_custom_paths_preserve_dry_run(
        self,
        mock_get_client,
        mock_loader,
        mock_dotenv,
    ):

        client = Mock()
        mock_get_client.return_value = client

        mock_loader.return_value = {
            "status": "dry_run",
            "executed": False,
        }

        raw_file = Path("custom_raw.json")
        processed_file = Path("custom_processed.json")

        with patch.dict(
            "os.environ",
            {
                "CLICKHOUSE_USER": "test_user",
                "CLICKHOUSE_PASSWORD": "test_password",
            },
        ):

            loader_main(
                raw_file=raw_file,
                processed_file=processed_file,
            )

        mock_loader.assert_called_once_with(
            client,
            execute=False,
            raw_file=raw_file,
            processed_file=processed_file,
        )

        client.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()