"""
Configuration Management
Loads and validates environment variables
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Environment
    environment: str = "development"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True
    log_level: str = "INFO"

    # Database Configuration
    db_host: str = "timescaledb"
    db_port: int = 5432
    db_name: str = "trading_db"
    db_user: str = "trading"
    db_password: str = "trading123"
    database_url: str = "postgresql://trading:trading123@timescaledb:5432/trading_db"

    # Redis Configuration
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_db: int = 0
    redis_url: str = "redis://redis:6379/0"

    # MinIO/S3 Configuration
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "trading-models"
    minio_secure: bool = False

    # Alpaca API Configuration
    alpaca_api_key: str = ""
    alpaca_secret_key: str = ""
    alpaca_paper: bool = True
    alpaca_base_url: str = "https://paper-api.alpaca.markets"

    # News & Sentiment APIs
    news_api_key: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "trading_bot_v1"

    # Trading Configuration
    default_symbols: List[str] = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA"]
    trading_hours_only: bool = True
    backtest_start_date: str = "2023-01-01"
    backtest_end_date: str = "2024-01-01"

    # Risk Management
    max_position_size: float = 10000.0
    max_total_exposure: float = 50000.0
    max_daily_loss: float = 1000.0
    max_positions: int = 10

    # Model Configuration
    model_checkpoint_path: str = "models/checkpoints/latest.pth"
    model_update_interval: int = 86400  # 24 hours
    feature_cache_ttl: int = 300  # 5 minutes

    # Security
    secret_key: str = "your-secret-key-change-this-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Monitoring
    sentry_dsn: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    slack_webhook_url: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
