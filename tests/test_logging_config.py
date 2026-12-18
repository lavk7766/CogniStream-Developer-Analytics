
import logging
import tempfile
import unittest

from pathlib import Path

from ingestion.common.logging_config import configure_logging


class TestLoggingConfig(unittest.TestCase):

    def setUp(self):
        # Create a separate temporary directory for each test.
        self.temp_dir = tempfile.TemporaryDirectory()

        # Register directory cleanup first.
        # unittest executes cleanups in reverse order.
        self.addCleanup(self.temp_dir.cleanup)

        self.log_path = (
            Path(self.temp_dir.name) / "ingestion.log"
        )

        # Give each test its own logger to avoid shared handlers.
        self.logger_name = (
            f"cognistream_test_logging_{self._testMethodName}"
        )

        self.logger = configure_logging(
            name=self.logger_name,
            log_file=self.log_path,
        )

        # Close handlers before deleting the temporary directory.
        self.addCleanup(self.close_logger_handlers)

    def close_logger_handlers(self):
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
            handler.close()

    def test_logger_creation(self):
        self.assertEqual(self.logger.level, logging.INFO)
        self.assertEqual(len(self.logger.handlers), 2)

        self.assertTrue(self.log_path.exists())

    def test_log_written_to_file(self):
        self.logger.info("Ingestion test successful")

        for handler in self.logger.handlers:
            handler.flush()

        content = self.log_path.read_text(encoding="utf-8")

        self.assertIn(
            "Ingestion test successful",
            content,
        )

    def test_duplicate_handlers_prevented(self):
        first_handler_ids = [
            id(handler) for handler in self.logger.handlers
        ]

        second_logger = configure_logging(
            name=self.logger_name,
            log_file=self.log_path,
        )

        second_handler_ids = [
            id(handler) for handler in second_logger.handlers
        ]

        self.assertIs(self.logger, second_logger)

        self.assertEqual(
            first_handler_ids,
            second_handler_ids,
        )

        self.assertEqual(len(second_logger.handlers), 2)


if __name__ == "__main__":
    unittest.main()
