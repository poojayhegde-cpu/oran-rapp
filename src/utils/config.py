"""Configuration management using Pydantic Settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings from environment variables."""

    # Application
    app_name: str = "oran-rapp"
    debug: bool = False
    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8000

    # Kafka
    kafka_enabled: bool = False
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_telemetry: str = "oran.telemetry"
    kafka_group_id: str = "oran-rapp-consumer"

    # Data Ingestion
    csv_data_path: str = "./data/sample_telemetry.csv"
    csv_poll_interval: int = 60

    # Anomaly Detection
    anomaly_contamination: float = 0.1
    anomaly_window_size: int = 100

    # Forecasting
    forecast_periods: int = 24
    forecast_interval_width: float = 0.95

    # Agent
    agent_alert_threshold: float = 0.85
    agent_a1_policy_enabled: bool = True

    class Config:
        """Pydantic config."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
