"""Configuration and logging setup for INVestment-less-go.

This package provides:
- Pydantic v2 BaseSettings for environment-based configuration
- structlog setup for structured JSON logging
- Async-first logging pipeline with correlation IDs
"""

from config.logging import setup_logging
from config.settings import Settings

__all__ = ["Settings", "setup_logging"]
