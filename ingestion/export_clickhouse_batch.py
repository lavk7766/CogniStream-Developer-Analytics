"""Export validated CogniStream events in ClickHouse-compatible formats."""

import argparse
import json
from pathlib import Path

from ingestion.common.clickhouse_adapter import serialize_clickhouse_batch
from ingestion.common.validation import validate_payload


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "data/generated/unified_events.json"
OUTPUT_DIR = BASE_DIR / "data/generated"


def export_clickhouse_batch(
    input_file: Path = INPUT_FILE,
    output_dir: Path = OUTPUT_DIR,
) -> dict:

    input_file = Path(input_file)
    output_dir = Path(output_dir)

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input dataset not found: {input_file}"
        )

    with input_file.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    errors = validate_payload(payload)

    if errors:
        raise ValueError(
            "Input dataset validation failed:\n"
            + "\n".join(errors)
        )

    batch = serialize_clickhouse_batch(payload["events"])

    output_dir.mkdir(parents=True, exist_ok=True)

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
            "records": records,
        }

        output_path = output_dir / filename

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(
                output,
                file,
                indent=2,
                ensure_ascii=False,
            )

        print(f"Exported {len(records)} records: {output_path}")

    print("\nClickHouse export completed successfully.")
    print(f"Total events exported: {payload['total_count']}")

    return {
        "status": "success",
        "input_file": str(input_file),
        "output_dir": str(output_dir),
        "total_count": payload["total_count"],
        "raw_count": len(batch["raw_events"]),
        "processed_count": len(batch["processed_events"]),
    }


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Export CogniStream events for ClickHouse"
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=INPUT_FILE,
        help="Path to the unified events JSON file",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory for ClickHouse export files",
    )

    args = parser.parse_args()

    export_clickhouse_batch(
        input_file=args.input,
        output_dir=args.output_dir,
    )


if __name__ == "__main__":
    main()