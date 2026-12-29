
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import polars as pl

from transformations.event_transformer import clean_events


class TestEventTransformer(unittest.TestCase):

    def make_event(self, **changes):

        event = {
            "event_id": "E001",
            "user_id": "DEV01",
            "project_id": "PRJ01",
            "source": "GitHub",
            "event_type": "commit",
            "event_timestamp": "2026-12-16T09:00:00Z",
            "duration_seconds": None,
            "ingested_at": datetime(2026, 12, 17, 7, 14)
        }

        event.update(changes)

        return event

    def make_dataframe(self, events):

        return pl.DataFrame(
            events,
            schema={
                "event_id": pl.String,
                "user_id": pl.String,
                "project_id": pl.String,
                "source": pl.String,
                "event_type": pl.String,
                "event_timestamp": pl.String,
                "duration_seconds": pl.Int64,
                "ingested_at": pl.Datetime("us")
            }
        )

    def test_valid_event(self):

        df = self.make_dataframe([
            self.make_event()
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 1)
        self.assertEqual(stats["valid_records"], 1)

    def test_duplicate_events(self):

        df = self.make_dataframe([
            self.make_event(),
            self.make_event()
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 1)
        self.assertEqual(
            stats["duplicate_records_removed"], 1
        )

    def test_missing_user_id(self):

        df = self.make_dataframe([
            self.make_event(user_id=None)
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)
        self.assertEqual(
            stats["invalid_records_removed"], 1
        )

    def test_empty_event_id(self):

        df = self.make_dataframe([
            self.make_event(event_id="   ")
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)

    def test_invalid_source(self):

        df = self.make_dataframe([
            self.make_event(source="Unknown")
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)

    def test_invalid_timestamp(self):

        df = self.make_dataframe([
            self.make_event(
                event_timestamp="invalid-date"
            )
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)

    def test_negative_duration(self):

        df = self.make_dataframe([
            self.make_event(duration_seconds=-100)
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)

    def test_duration_out_of_range(self):

        df = self.make_dataframe([
            self.make_event(
                duration_seconds=4294967296
            )
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 0)

    def test_nullable_duration(self):

        df = self.make_dataframe([
            self.make_event(duration_seconds=None)
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 1)

        self.assertIsNone(
            cleaned["duration_seconds"][0]
        )

    def test_valid_coding_duration(self):

        df = self.make_dataframe([
            self.make_event(
                source="VSCode",
                event_type="coding_session",
                duration_seconds=5400
            )
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(cleaned.height, 1)

        self.assertEqual(
            cleaned["duration_seconds"][0], 5400
        )

        self.assertEqual(
            cleaned.schema["duration_seconds"],
            pl.UInt32
        )

    def test_whitespace_cleaning(self):

        df = self.make_dataframe([
            self.make_event(
                event_id=" E001 ",
                user_id=" DEV01 "
            )
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(
            cleaned["event_id"][0], "E001"
        )

        self.assertEqual(
            cleaned["user_id"][0], "DEV01"
        )

    def test_utc_timestamp_conversion(self):

        df = self.make_dataframe([
            self.make_event()
        ])

        cleaned, stats = clean_events(df)

        self.assertEqual(
            cleaned.schema["event_timestamp"],
            pl.Datetime("us", "UTC")
        )

    def test_parquet_save_and_reload(self):

        df = self.make_dataframe([
            self.make_event(event_id="E001"),
            self.make_event(event_id="E002")
        ])

        cleaned, stats = clean_events(df)

        with tempfile.TemporaryDirectory() as temp_dir:

            output_file = Path(temp_dir) / "test_events.parquet"

            cleaned.write_parquet(output_file)

            verified = pl.read_parquet(output_file)

            # Verify record count
            self.assertEqual(
                verified.height,
                cleaned.height
            )

            # Verify schema
            self.assertEqual(
                verified.schema,
                cleaned.schema
            )

            # Verify duplicate records
            duplicate_count = (
                verified
                .group_by(["source", "event_id"])
                .len()
                .filter(pl.col("len") > 1)
                .height
            )

            self.assertEqual(duplicate_count, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
