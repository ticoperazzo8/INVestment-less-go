"""config/settings.py

Pydantic v2 BaseSettings for configuration management.
Loads from .env file and environment variables with validation.
"""

from typing import Literal

from pydantic import Field, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class DataProviderSettings(BaseSettings):
    """Settings for data providers (Yahoo Finance, Alpha Vantage, etc.).

    Parameters
    ----------
    yahoo_finance_timeout : int
        HTTP timeout in seconds for Yahoo Finance API calls. Default: 10.
    alpha_vantage_api_key : str | None
        API key for Alpha Vantage (optional for free tier, required for paid).
    alpha_vantage_base_url : HttpUrl
        Base URL for Alpha Vantage API.
    retry_max_attempts : int
        Maximum number of retry attempts with exponential backoff. Default: 3.
    retry_initial_delay : float
        Initial delay (seconds) for exponential backoff. Default: 0.5.
    """

    yahoo_finance_timeout: int = Field(default=10, ge=1, le=60)
    alpha_vantage_api_key: str | None = Field(default=None)
    alpha_vantage_base_url: HttpUrl = Field(
        default="https://www.alphavantage.co"
    )
    retry_max_attempts: int = Field(default=3, ge=1, le=10)
    retry_initial_delay: float = Field(default=0.5, ge=0.1, le=5.0)

    model_config = SettingsConfigDict(
        env_prefix="DATA_",
        case_sensitive=False,
    )


class DatabaseSettings(BaseSettings):
    """Settings for database connections (SQLAlchemy async ORM).

    Parameters
    ----------
    url : str
        SQLAlchemy async database URL. Must start with 'postgresql+asyncpg://'.
    pool_size : int
        Connection pool size. Default: 20.
    max_overflow : int
        Maximum overflow connections. Default: 10.
    pool_recycle : int
        Recycle connections older than N seconds. Default: 3600 (1 hour).
    echo : bool
        Log all SQL statements. Default: False.
    """

    url: str = Field(
        default="sqlite+aiosqlite:///:memory:",
        description="Async database URL",
    )
    pool_size: int = Field(default=20, ge=5, le=100)
    max_overflow: int = Field(default=10, ge=0, le=50)
    pool_recycle: int = Field(default=3600, ge=600, le=86400)
    echo: bool = Field(default=False)

    model_config = SettingsConfigDict(
        env_prefix="DB_",
        case_sensitive=False,
    )


class CacheSettings(BaseSettings):
    """Settings for caching (Redis via aiocache).

    Parameters
    ----------
    backend : str
        Cache backend: 'memory' (in-process), 'redis', or 'memcached'.
    redis_url : str | None
        Redis URL for backend='redis'. Format: redis://host:port/db.
    default_ttl : int
        Default cache TTL in seconds. Default: 300 (5 minutes).
    """

    backend: Literal["memory", "redis", "memcached"] = Field(
        default="memory"
    )
    redis_url: str | None = Field(
        default=None, description="Redis URL (only for backend='redis')"
    )
    default_ttl: int = Field(default=300, ge=1, le=86400)

    model_config = SettingsConfigDict(
        env_prefix="CACHE_",
        case_sensitive=False,
    )


class LoggingSettings(BaseSettings):
    """Settings for structlog configuration.

    Parameters
    ----------
    level : str
        Minimum log level: DEBUG, INFO, WARNING, ERROR, CRITICAL.
    format : str
        Output format: 'json' for production, 'console' for development.
    processors : list[str]
        Processor pipeline. Defaults to standard JSON + timestamp.
    """

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )
    format: Literal["json", "console"] = Field(default="json")

    model_config = SettingsConfigDict(
        env_prefix="LOG_",
        case_sensitive=False,
    )


class APISettings(BaseSettings):
    """Settings for FastAPI application.

    Parameters
    ----------
    host : str
        API server bind address. Default: 0.0.0.0.
    port : int
        API server port. Default: 8000.
    debug : bool
        Enable debug mode. Default: False (use False in production).
    jwt_secret : str
        Secret key for JWT token signing.
    jwt_algorithm : str
        JWT algorithm. Default: HS256.
    jwt_expire_minutes : int
        JWT token expiration in minutes. Default: 60.
    """

    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)
    debug: bool = Field(default=False)
    jwt_secret: str = Field(
        default="your-secret-key-change-in-production",
        min_length=32,
    )
    jwt_algorithm: str = Field(default="HS256")
    jwt_expire_minutes: int = Field(default=60, ge=1, le=10080)

    model_config = SettingsConfigDict(
        env_prefix="API_",
        case_sensitive=False,
    )


class StrategySettings(BaseSettings):
    """Settings for trading strategy parameters.

    Parameters
    ----------
    kelly_fraction : float
        Fraction of full Kelly to use for position sizing. Default: 0.25.
    max_position_size : float
        Maximum position as % of portfolio. Default: 0.10 (10%).
    rebalance_threshold : float
        Drift threshold (%) to trigger rebalancing. Default: 5.0.
    lookback_period : int
        Historical lookback in days for metrics. Default: 252 (1 year).
    """

    kelly_fraction: float = Field(default=0.25, ge=0.01, le=1.0)
    max_position_size: float = Field(default=0.10, ge=0.01, le=0.50)
    rebalance_threshold: float = Field(default=5.0, ge=0.1, le=50.0)
    lookback_period: int = Field(default=252, ge=20, le=2520)

    model_config = SettingsConfigDict(
        env_prefix="STRATEGY_",
        case_sensitive=False,
    )


class Settings(BaseSettings):
    """Master settings container for the entire application.

    Loads configuration from .env file and environment variables with
    full validation. All sub-settings are nested Pydantic models.

    Example
    -------
    >>> settings = Settings()
    >>> print(settings.api.host, settings.api.port)
    0.0.0.0 8000
    >>> print(settings.database.url)
    sqlite+aiosqlite:///:memory:
    """

    app_name: str = Field(default="INVestment-less-go")
    environment: Literal["development", "staging", "production"] = Field(
        default="development"
    )

    api: APISettings = Field(default_factory=APISettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    cache: CacheSettings = Field(default_factory=CacheSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    data_provider: DataProviderSettings = Field(
        default_factory=DataProviderSettings
    )
    strategy: StrategySettings = Field(default_factory=StrategySettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        case_sensitive=False,
    )

    def __repr__(self) -> str:
        """Safe repr that doesn't expose secrets."""
        return (
            f"Settings(app_name={self.app_name}, "
            f"environment={self.environment})"
        )
