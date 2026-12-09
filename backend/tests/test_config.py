from app.core.config import Settings


def test_settings_defaults():
    """Verify default application settings."""
    settings = Settings()
    assert settings.APP_NAME == "AI Interview Intelligence & Coaching Platform"
    assert settings.APP_VERSION == "0.1.0"
    assert settings.ENVIRONMENT == "development"
    assert settings.DEBUG is True
    assert settings.CODE_EXECUTION_ENABLED is True
    assert settings.is_production is False
    assert "http://localhost:5173" in settings.CORS_ORIGINS
    assert "postgresql+asyncpg://" in settings.DATABASE_URL


def test_settings_cors_origins_parsing():
    """Verify CORS origins field validator parsing from string and JSON list."""
    # Comma-separated string
    s1 = Settings(CORS_ORIGINS="http://test.com, http://example.com")
    assert s1.CORS_ORIGINS == ["http://test.com", "http://example.com"]

    # JSON formatted list string
    s2 = Settings(CORS_ORIGINS='["http://alpha.com", "http://beta.com"]')
    assert s2.CORS_ORIGINS == ["http://alpha.com", "http://beta.com"]

    # List of strings
    s3 = Settings(CORS_ORIGINS=["http://gamma.com"])
    assert s3.CORS_ORIGINS == ["http://gamma.com"]


def test_settings_cors_origins_from_env(monkeypatch):
    """Verify CORS_ORIGINS parses cleanly from EnvSettingsSource when supplied as a JSON array string."""
    monkeypatch.setenv("CORS_ORIGINS", '["https://ai-interview-frontend.onrender.com"]')
    env_settings = Settings(_env_file=None)
    assert env_settings.CORS_ORIGINS == ["https://ai-interview-frontend.onrender.com"]


def test_settings_database_url_normalization():
    """Verify central normalization of PostgreSQL and SQLite connection strings to async drivers."""
    # Standard postgresql:// -> postgresql+asyncpg://
    s1 = Settings(DATABASE_URL="postgresql://user:pass@localhost:5432/testdb")
    assert s1.DATABASE_URL == "postgresql+asyncpg://user:pass@localhost:5432/testdb"
    assert s1.sync_database_url == "postgresql://user:pass@localhost:5432/testdb"

    # Heroku-style postgres:// -> postgresql+asyncpg://
    s2 = Settings(DATABASE_URL="postgres://user:pass@localhost:5432/testdb")
    assert s2.DATABASE_URL == "postgresql+asyncpg://user:pass@localhost:5432/testdb"
    assert s2.sync_database_url == "postgresql://user:pass@localhost:5432/testdb"

    # SQLite conversion
    s3 = Settings(DATABASE_URL="sqlite:///test.db")
    assert s3.DATABASE_URL == "sqlite+aiosqlite:///test.db"
    assert s3.sync_database_url == "sqlite:///test.db"


def test_settings_is_production_property():
    """Verify is_production property behavior."""
    dev_settings = Settings(ENVIRONMENT="development")
    assert dev_settings.is_production is False

    prod_settings = Settings(ENVIRONMENT="production")
    assert prod_settings.is_production is True
