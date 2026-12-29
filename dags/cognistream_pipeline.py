
"""
CogniStream Developer Analytics Pipeline DAG.

Requires the ingestion and ClickHouse modules to be available
in the Airflow environment's Python path.

Live loading requires an explicit execution setting and approval phrase.
"""

from __future__ import annotations

import hashlib
import logging
import os
import sys
from pathlib import Path
from datetime import timedelta

import pendulum

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import clickhouse_connect

from airflow.sdk import DAG, Param, task
from airflow.exceptions import AirflowException

from ingestion.runner import run_ingestion
from ingestion.export_clickhouse_batch import main as export_batch
from ingestion.validate_clickhouse_exports import (
    validate_clickhouse_exports,
)
from ingestion.clickhouse_tasks import (
    check_database_readiness,
    validate_clickhouse_database,
)
from ingestion.insert_clickhouse_batch import load_clickhouse_batch


logger = logging.getLogger("cognistream.airflow")

DATA_DIR = PROJECT_ROOT / "data" / "generated"

UNIFIED_FILE = DATA_DIR / "unified_events.json"
RAW_FILE = DATA_DIR / "clickhouse_raw_records.json"
PROCESSED_FILE = DATA_DIR / "clickhouse_processed_records.json"

APPROVAL_PHRASE = "APPROVE_LIVE_LOAD"
def notify_task_failure(context):
    """Log useful context when an Airflow task fails."""

    task_instance = context.get("task_instance")
    exception = context.get("exception")

    logger.error(
        "CogniStream task failure | DAG: %s | Task: %s | Run: %s | Error: %s",
        task_instance.dag_id if task_instance else "unknown",
        task_instance.task_id if task_instance else "unknown",
        task_instance.run_id if task_instance else "unknown",
        exception,
    )

def get_clickhouse_client():
    """Create a ClickHouse client from Airflow environment secrets."""

    required = [
        "CLICKHOUSE_HOST",
        "CLICKHOUSE_USER",
        "CLICKHOUSE_PASSWORD",
    ]

    missing = [key for key in required if not os.getenv(key)]

    if missing:
        raise AirflowException(
            f"Missing ClickHouse configuration: {missing}"
        )

    return clickhouse_connect.get_client(
        host=os.environ["CLICKHOUSE_HOST"],
        port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
        username=os.environ["CLICKHOUSE_USER"],
        password=os.environ["CLICKHOUSE_PASSWORD"],
        database="cognistream",
    )


def calculate_sha256(path: Path) -> str:
    """Calculate the SHA-256 checksum of a batch artifact."""

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


with DAG(
    dag_id="cognistream_developer_analytics",
    description="Ingest, export, validate and load CogniStream events",
    schedule="@daily",
    start_date=pendulum.datetime(2026, 12, 28, tz="Asia/Kolkata"),
    catchup=False,
    max_active_runs=1,
    default_args={
    "owner": "lav-kumar",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": notify_task_failure,
    },
    params={
        "github_mode": Param(
            "mock",
            type="string",
            enum=["mock", "live"],
        ),
        "github_owner": Param("", type="string"),
        "github_repo": Param("", type="string"),
        "execute_load": Param(False, type="boolean"),
        "approval_phrase": Param("", type="string"),
    },
    tags=["cognistream", "ingestion", "clickhouse"],
) as dag:

    @task
    def ingest_activity_events() -> dict:
        """Run the unified developer activity ingestion pipeline."""

        from airflow.sdk import get_current_context

        context = get_current_context()
        params = context["params"]

        github_mode = params["github_mode"]

        if github_mode == "live":
            if not params["github_owner"] or not params["github_repo"]:
                raise AirflowException(
                    "Live GitHub ingestion requires owner and repository."
                )

        summary = run_ingestion(
            count_per_source=25,
            seed=42,
            project_id="COGNI-CORE",
            per_page=10,
            output_path=str(UNIFIED_FILE),
            github_mode=github_mode,
            github_owner=params["github_owner"] or None,
            github_repo=params["github_repo"] or None,
            github_token=os.getenv("GITHUB_TOKEN"),
        )

        if summary.get("status") != "success":
            raise AirflowException("Ingestion did not report success.")

        logger.info("Ingestion summary: %s", summary)
        return summary

    @task
    def export_clickhouse_batch_task(ingestion_summary: dict) -> dict:
        """Generate raw and processed ClickHouse export files."""

        if not UNIFIED_FILE.exists():
            raise AirflowException("Unified event file was not created.")

        export_batch()

        for path in (RAW_FILE, PROCESSED_FILE):
            if not path.exists():
                raise AirflowException(
                    f"Expected export file is missing: {path}"
                )

        result = {
            "status": "success",
            "raw_file": str(RAW_FILE),
            "processed_file": str(PROCESSED_FILE),
            "ingestion_total": ingestion_summary["total_count"],
        }

        logger.info("Export result: %s", result)
        return result

    @task
    def validate_export_files_task(export_summary: dict) -> dict:
        """Validate both ClickHouse export envelopes."""

        errors = validate_clickhouse_exports()

        if errors:
            raise AirflowException(
                "Export validation failed: " + "; ".join(errors)
            )

        result = {
            "status": "success",
            "raw_sha256": calculate_sha256(RAW_FILE),
            "processed_sha256": calculate_sha256(PROCESSED_FILE),
        }

        logger.info("Export validation passed: %s", result)
        return result

    @task
    def check_database_readiness_task(validation_summary: dict) -> dict:
        """Check ClickHouse connectivity and required tables."""

        client = get_clickhouse_client()

        try:
            result = check_database_readiness(client)
            logger.info("Database readiness: %s", result)
            return result
        finally:
            client.close()

    @task
    def preview_clickhouse_batch_task(
        readiness_summary: dict,
        validation_summary: dict,
    ) -> dict:
        """Preview the batch without inserting records."""

        if readiness_summary.get("status") != "success":
            raise AirflowException("Database is not ready.")

        client = get_clickhouse_client()

        try:
            result = load_clickhouse_batch(
                client,
                execute=False,
                raw_file=RAW_FILE,
                processed_file=PROCESSED_FILE,
            )

            if result.get("status") != "dry_run":
                raise AirflowException("Expected dry-run result.")

            if result.get("executed") is not False:
                raise AirflowException(
                    "Dry-run unexpectedly reports execution."
                )

            result["raw_sha256"] = validation_summary["raw_sha256"]
            result["processed_sha256"] = (
                validation_summary["processed_sha256"]
            )

            logger.info("ClickHouse dry-run result: %s", result)
            return result
        finally:
            client.close()

    @task
    def approve_live_load_task(preview_summary: dict) -> dict:
        """
        Enforce the explicit execution and approval parameters.

        The approval phrase is supplied when triggering the DAG.
        Review the dry-run result before authorizing an execution run.
        """

        from airflow.sdk import get_current_context

        context = get_current_context()
        params = context["params"]

        if not params["execute_load"]:
            logger.info(
                "Preview mode selected. No database records will be inserted."
            )
            return {"approved": False, "mode": "preview"}

        if params["approval_phrase"] != APPROVAL_PHRASE:
            raise AirflowException(
                "Live loading blocked: explicit approval phrase is required."
            )

        if preview_summary.get("status") != "dry_run":
            raise AirflowException("A successful dry run is required.")

        logger.warning(
            "Explicit live-load approval supplied for this DAG run."
        )

        return {"approved": True, "mode": "execute"}

    @task
    def execute_clickhouse_batch_task(
        approval_summary: dict,
        validation_summary: dict,
    ) -> dict:
        """Insert missing ClickHouse records only after approval."""

        if not approval_summary.get("approved"):
            logger.info("Live load not approved; skipping insertion.")
            return {"status": "skipped", "executed": False}

        # Prevent the files changing between preview and execution.
        if calculate_sha256(RAW_FILE) != validation_summary["raw_sha256"]:
            raise AirflowException("Raw export changed after validation.")

        if (
            calculate_sha256(PROCESSED_FILE)
            != validation_summary["processed_sha256"]
        ):
            raise AirflowException(
                "Processed export changed after validation."
            )

        client = get_clickhouse_client()

        try:
            result = load_clickhouse_batch(
                client,
                execute=True,
                raw_file=RAW_FILE,
                processed_file=PROCESSED_FILE,
            )

            if result.get("status") != "success":
                raise AirflowException("ClickHouse load failed.")

            logger.info("ClickHouse execution result: %s", result)
            return result
        finally:
            client.close()

    @task
    def validate_database_task(load_summary: dict) -> dict:
        """Validate database integrity after a successful live load."""

        if load_summary.get("executed") is not True:
            logger.info(
                "No live load was executed; database validation is skipped."
            )
            return {"status": "skipped"}

        client = get_clickhouse_client()

        try:
            result = validate_clickhouse_database(client)
            logger.info("Final database validation: %s", result)
            return result
        finally:
            client.close()

    ingestion = ingest_activity_events()

    exported = export_clickhouse_batch_task(ingestion)

    export_validation = validate_export_files_task(exported)

    readiness = check_database_readiness_task(export_validation)

    preview = preview_clickhouse_batch_task(
        readiness,
        export_validation,
    )

    approval = approve_live_load_task(preview)

    loaded = execute_clickhouse_batch_task(
        approval,
        export_validation,
    )

    validate_database_task(loaded)
