"""Shared pytest fixtures for all test modules."""

import uuid
from typing import Any, AsyncGenerator, Generator

import pytest
from unittest.mock import AsyncMock, MagicMock

from config.settings import Settings
from config.logging import setup_logging, LoggingSettings


@pytest.fixture(scope="session")
def settings() -> Settings:
    """Provide application settings with test defaults."""
    return Settings(
        environment="testing",
        database=dict(
            url="sqlite+aiosqlite:///:memory:",
            echo=False,
        ),
        cache=dict(backend="memory"),
        logging=dict(level="DEBUG", format="console"),
        api=dict(debug=True, jwt_secret="test-secret-key-min-32-chars-ok"),
    )


@pytest.fixture(scope="session", autouse=True)
def setup_test_logging() -> None:
    """Initialize logging for all tests."""
    setup_logging(LoggingSettings(level="DEBUG", format="console"))


@pytest.fixture
def correlation_id() -> str:
    """Generate a unique correlation ID for request tracing."""
    return str(uuid.uuid4())


@pytest.fixture
def mock_http_client() -> AsyncMock:
    """Provide a mocked async HTTP client."""
    return AsyncMock()


@pytest.fixture
def mock_db_session() -> MagicMock:
    """Provide a mocked SQLAlchemy async session."""
    return MagicMock()
