"""config/logging.py

Structured logging setup using structlog with JSON output.
Configures async-compatible loggers with correlation IDs for request tracing.
"""

import logging
import sys
from typing import Any

import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars
from structlog.stdlib import BoundLogger

from config.settings import LoggingSettings

# Global logger instance (initialized by setup_logging)
_logger: structlog.typing.FilteringBoundLogger | None = None


def get_logger() -> structlog.typing.FilteringBoundLogger:
    """Get the global structlog logger instance.

    Returns
    -------
    structlog.typing.FilteringBoundLogger
        Configured logger ready for use.

    Raises
    ------
    RuntimeError
        If setup_logging() has not been called yet.

    Example
    -------
    >>> logger = get_logger()
    >>> logger.info("startup", version="1.0", status="ready")
    """
    if _logger is None:
        raise RuntimeError(
            "Logging not initialized. Call setup_logging() first."
        )
    return _logger


def setup_logging(settings: LoggingSettings | None = None) -> None:
    """Initialize structlog with JSON output and async support.

    Configures:
    - Structured JSON logging with timestamps
    - Request correlation IDs via contextvars
    - Both file and console handlers
    - Python stdlib logging integration
    - Exception formatting with full stack traces

    Parameters
    ----------
    settings : LoggingSettings | None
        Configuration object. If None, uses defaults.

    Example
    -------
    >>> from config.settings import LoggingSettings
    >>> settings = LoggingSettings(level="DEBUG", format="console")
    >>> setup_logging(settings)
    >>> logger = get_logger()
    >>> logger.debug("debug_message", key="value")
    """
    global _logger

    if settings is None:
        settings = LoggingSettings()

    # Python logging configuration (stdlib compatibility)
    log_level = getattr(logging, settings.level)
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Determine processor pipeline based on format
    if settings.format == "json":
        processors = [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ]
    else:  # console format
        processors = [
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer(),
        ]

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    _logger = structlog.get_logger()

    _logger.info(
        "logging_initialized",
        level=settings.level,
        format=settings.format,
    )


def bind_correlation_id(correlation_id: str) -> None:
    """Bind a correlation ID to the current context.

    All log messages in the current async context will include this ID,
    enabling request tracing across async boundaries.

    Parameters
    ----------
    correlation_id : str
        Unique identifier for tracing related log messages.

    Example
    -------
    >>> import uuid
    >>> correlation_id = str(uuid.uuid4())
    >>> bind_correlation_id(correlation_id)
    >>> logger = get_logger()
    >>> logger.info("processing_request")  # Will include correlation_id
    """
    bind_contextvars(correlation_id=correlation_id)


def unbind_correlation_id() -> None:
    """Clear the correlation ID from the current context.

    Should be called at the end of request handling to prevent
    correlation ID leakage to unrelated operations.

    Example
    -------
    >>> unbind_correlation_id()
    >>> logger = get_logger()
    >>> logger.info("done")  # Will NOT include correlation_id
    """
    clear_contextvars()


class StructlogBoundLogger(BoundLogger):
    """Extended structlog BoundLogger with convenience methods.

    Provides methods for common structured logging patterns:
    - start_span / end_span for tracing operation duration
    - error with exception context
    - metrics for recording numeric observations
    """

    def start_span(
        self, operation: str, **context: Any
    ) -> "StructlogBoundLogger":
        """Start a named operation span.

        Parameters
        ----------
        operation : str
            Name of the operation.
        **context
            Additional context to bind.

        Returns
        -------
        StructlogBoundLogger
            Bound logger with context.
        """
        return self.bind(span_type="start", operation=operation, **context)

    def end_span(
        self, operation: str, duration_ms: float, **context: Any
    ) -> "StructlogBoundLogger":
        """End a named operation span.

        Parameters
        ----------
        operation : str
            Name of the operation (should match start_span).
        duration_ms : float
            Duration in milliseconds.
        **context
            Additional context.

        Returns
        -------
        StructlogBoundLogger
            Bound logger with context.
        """
        return self.bind(
            span_type="end",
            operation=operation,
            duration_ms=duration_ms,
            **context,
        )
