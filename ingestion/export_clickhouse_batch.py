
"""Export validated CogniStream events in ClickHouse-compatible formats."""

import json
from pathlib import Path

from ingestion.common.clickhouse_adapter import serialize_clickhouse_batch
from ingestion.common.validation import validate_payload


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data/generated/unified_events.json"
OUTPUT_DIR = BASE_DIR / "data/generated"


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input dataset not found: {INPUT_FILE}")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    errors = validate_payload(payload)
    if errors:
        raise ValueError(
            "Input dataset validation failed:\n" + "\n".join(errors)
        )

    batch = serialize_clickhouse_batch(payload["events"])

    exports = {
        "raw_events": "clickhouse_raw_records.json",
        "processed_events": "clickhouse_processed_records.json",
    }

    for record_type, filename in exports.items():
        records = batch[record_type]

        output = {
            "table": f"cognistream.{record_type}",
            "generated_at": payload["generated_at"],
            "total_count": len(records),
            "source_counts": payload["source_counts"],
            "records": records,
        }

        output_path = OUTPUT_DIR / filename

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(output, file, indent=2, ensure_ascii=False)

        print(f"Exported {len(records)} records: {output_path}")

    print("\nClickHouse export completed successfully.")
    print(f"Total events exported: {payload['total_count']}")


if __name__ == "__main__":
    main()
