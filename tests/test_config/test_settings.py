"""test_config/test_settings.py

Unit tests for configuration settings and validation.
"""

import pytest
from pydantic import ValidationError

from config.settings import (
    Settings,
    APISettings,
    DatabaseSettings,
    CacheSettings,
    LoggingSettings,
    DataProviderSettings,
    StrategySettings,
)


class TestAPISettings:
    """Tests for APISettings validation."""

    def test_defaults(self) -> None:
        """Test API settings default values."""
        settings = APISettings()
        assert settings.host == "0.0.0.0"
        assert settings.port == 8000
        assert settings.debug is False
        assert settings.jwt_algorithm == "HS256"
        assert settings.jwt_expire_minutes == 60

    def test_port_validation(self) -> None:
        """Test that port must be in valid range."""
        with pytest.raises(ValidationError):
            APISettings(port=0)
        with pytest.raises(ValidationError):
            APISettings(port=65536)

    def test_jwt_secret_length(self) -> None:
        """Test that JWT secret must be at least 32 characters."""
        with pytest.raises(ValidationError):
            APISettings(jwt_secret="short")

    def test_valid_jwt_algorithm(self) -> None:
        """Test JWT algorithm setting."""
        settings = APISettings(jwt_secret="a" * 32, jwt_algorithm="HS256")
        assert settings.jwt_algorithm == "HS256"


class TestDatabaseSettings:
    """Tests for DatabaseSettings validation."""

    def test_defaults(self) -> None:
        """Test database settings defaults."""
        settings = DatabaseSettings()
        assert settings.url == "sqlite+aiosqlite:///:memory:"
        assert settings.pool_size == 20
        assert settings.max_overflow == 10
        assert settings.pool_recycle == 3600
        assert settings.echo is False

    def test_pool_size_validation(self) -> None:
        """Test that pool_size must be in valid range."""
        with pytest.raises(ValidationError):
            DatabaseSettings(pool_size=4)
        with pytest.raises(ValidationError):
            DatabaseSettings(pool_size=101)

    def test_pool_recycle_validation(self) -> None:
        """Test that pool_recycle must be reasonable."""
        with pytest.raises(ValidationError):
            DatabaseSettings(pool_recycle=100)
        with pytest.raises(ValidationError):
            DatabaseSettings(pool_recycle=100000)


class TestCacheSettings:
    """Tests for CacheSettings validation."""

    def test_defaults(self) -> None:
        """Test cache settings defaults."""
        settings = CacheSettings()
        assert settings.backend == "memory"
        assert settings.redis_url is None
        assert settings.default_ttl == 300

    def test_valid_backends(self) -> None:
        """Test that all backend options are valid."""
        for backend in ["memory", "redis", "memcached"]:
            settings = CacheSettings(backend=backend)
            assert settings.backend == backend

    def test_ttl_validation(self) -> None:
        """Test that TTL must be positive."""
        with pytest.raises(ValidationError):
            CacheSettings(default_ttl=0)
        with pytest.raises(ValidationError):
            CacheSettings(default_ttl=100000)


class TestLoggingSettings:
    """Tests for LoggingSettings validation."""

    def test_defaults(self) -> None:
        """Test logging settings defaults."""
        settings = LoggingSettings()
        assert settings.level == "INFO"
        assert settings.format == "json"

    def test_valid_levels(self) -> None:
        """Test all valid log levels."""
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            settings = LoggingSettings(level=level)
            assert settings.level == level

    def test_valid_formats(self) -> None:
        """Test all valid output formats."""
        for fmt in ["json", "console"]:
            settings = LoggingSettings(format=fmt)
            assert settings.format == fmt


class TestDataProviderSettings:
    """Tests for DataProviderSettings validation."""

    def test_defaults(self) -> None:
        """Test data provider defaults."""
        settings = DataProviderSettings()
        assert settings.yahoo_finance_timeout == 10
        assert settings.alpha_vantage_api_key is None
        assert settings.retry_max_attempts == 3
        assert settings.retry_initial_delay == 0.5

    def test_timeout_validation(self) -> None:
        """Test that timeout must be reasonable."""
        with pytest.raises(ValidationError):
            DataProviderSettings(yahoo_finance_timeout=0)
        with pytest.raises(ValidationError):
            DataProviderSettings(yahoo_finance_timeout=61)

    def test_retry_validation(self) -> None:
        """Test retry parameters validation."""
        with pytest.raises(ValidationError):
            DataProviderSettings(retry_max_attempts=0)
        with pytest.raises(ValidationError):
            DataProviderSettings(retry_initial_delay=0.05)


class TestStrategySettings:
    """Tests for StrategySettings validation."""

    def test_defaults(self) -> None:
        """Test strategy settings defaults."""
        settings = StrategySettings()
        assert settings.kelly_fraction == 0.25
        assert settings.max_position_size == 0.10
        assert settings.rebalance_threshold == 5.0
        assert settings.lookback_period == 252

    def test_kelly_fraction_validation(self) -> None:
        """Test that Kelly fraction is between 0 and 1."""
        with pytest.raises(ValidationError):
            StrategySettings(kelly_fraction=0.0)
        with pytest.raises(ValidationError):
            StrategySettings(kelly_fraction=1.1)

    def test_position_size_validation(self) -> None:
        """Test that max position size is reasonable."""
        with pytest.raises(ValidationError):
            StrategySettings(max_position_size=0.005)
        with pytest.raises(ValidationError):
            StrategySettings(max_position_size=0.51)


class TestMasterSettings:
    """Tests for the master Settings container."""

    def test_all_subsettings_initialized(self) -> None:
        """Test that all sub-settings are properly initialized."""
        settings = Settings()
        assert isinstance(settings.api, APISettings)
        assert isinstance(settings.database, DatabaseSettings)
        assert isinstance(settings.cache, CacheSettings)
        assert isinstance(settings.logging, LoggingSettings)
        assert isinstance(settings.data_provider, DataProviderSettings)
        assert isinstance(settings.strategy, StrategySettings)

    def test_environment_options(self) -> None:
        """Test valid environment values."""
        for env in ["development", "staging", "production"]:
            settings = Settings(environment=env)
            assert settings.environment == env

    def test_repr_safety(self) -> None:
        """Test that repr doesn't expose secrets."""
        settings = Settings()
        repr_str = repr(settings)
        # Should not contain sensitive data
        assert "jwt_secret" not in repr_str
        assert settings.app_name in repr_str
        assert settings.environment in repr_str

    def test_nested_updates(self) -> None:
        """Test updating nested settings."""
        settings = Settings(
            api=dict(port=9000),
            database=dict(echo=True),
        )
        assert settings.api.port == 9000
        assert settings.database.echo is True
        # Other defaults should still work
        assert settings.api.host == "0.0.0.0"
