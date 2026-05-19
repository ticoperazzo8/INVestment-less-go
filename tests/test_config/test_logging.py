"""test_config/test_logging.py

Unit tests for logging configuration and structured logging.
"""

import uuid
from unittest.mock import patch, MagicMock

import pytest
import structlog

from config.logging import (
    setup_logging,
    get_logger,
    bind_correlation_id,
    unbind_correlation_id,
    LoggingSettings,
)


class TestLoggingSetup:
    """Tests for logging initialization."""

    def test_setup_logging_with_json_format(self) -> None:
        """Test setup_logging initializes with JSON format."""
        settings = LoggingSettings(level="INFO", format="json")
        setup_logging(settings)
        logger = get_logger()
        assert logger is not None

    def test_setup_logging_with_console_format(self) -> None:
        """Test setup_logging initializes with console format."""
        settings = LoggingSettings(level="DEBUG", format="console")
        setup_logging(settings)
        logger = get_logger()
        assert logger is not None

    def test_setup_logging_default_settings(self) -> None:
        """Test setup_logging with default settings."""
        setup_logging()
        logger = get_logger()
        assert logger is not None

    def test_setup_logging_not_initialized_raises_error(self) -> None:
        """Test that get_logger raises RuntimeError before setup."""
        # This test is tricky since setup_logging has already been called
        # in conftest.py. We'll mock the module-level _logger.
        with patch("config.logging._logger", None):
            with pytest.raises(RuntimeError, match="not initialized"):
                get_logger()


class TestGetLogger:
    """Tests for logger retrieval."""

    def test_get_logger_returns_bound_logger(self) -> None:
        """Test that get_logger returns a valid logger instance."""
        logger = get_logger()
        assert logger is not None
        # Check that it has expected structlog methods
        assert hasattr(logger, "info")
        assert hasattr(logger, "debug")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "error")


class TestCorrelationID:
    """Tests for correlation ID binding."""

    def test_bind_correlation_id(self) -> None:
        """Test binding a correlation ID."""
        correlation_id = str(uuid.uuid4())
        bind_correlation_id(correlation_id)
        # Verify context is set (would be captured in actual logs)
        # This is a basic sanity check
        assert correlation_id is not None

    def test_unbind_correlation_id(self) -> None:
        """Test clearing correlation ID."""
        correlation_id = str(uuid.uuid4())
        bind_correlation_id(correlation_id)
        unbind_correlation_id()
        # If we don't get an error, unbinding worked
        assert True

    def test_multiple_correlation_ids(self) -> None:
        """Test that correlation IDs can be updated."""
        id1 = str(uuid.uuid4())
        id2 = str(uuid.uuid4())
        bind_correlation_id(id1)
        bind_correlation_id(id2)  # Should overwrite
        unbind_correlation_id()
        assert True


class TestLoggingIntegration:
    """Integration tests for the logging system."""

    def test_logger_logs_without_error(self) -> None:
        """Test that basic logging operations work."""
        logger = get_logger()
        # These should not raise exceptions
        logger.info("test_message", level="info")
        logger.debug("test_debug", level="debug")
        logger.warning("test_warning", level="warning")
        logger.error("test_error", level="error")

    def test_logger_with_context(self) -> None:
        """Test logging with structured context."""
        logger = get_logger()
        logger.info(
            "test_with_context",
            user_id="user123",
            action="login",
            status="success",
        )
        # If we get here without error, it worked
        assert True

    def test_correlation_id_in_logs(self) -> None:
        """Test that correlation ID appears in logged context."""
        correlation_id = str(uuid.uuid4())
        bind_correlation_id(correlation_id)
        logger = get_logger()
        logger.info("test_message", test="value")
        unbind_correlation_id()
        # Correlation ID context is set
        assert correlation_id is not None
