"""Ingestion manager for unified data source handling."""

import logging
from typing import Optional

from src.ingestion.csv_source import CSVIngester
from src.ingestion.kafka_source import KafkaIngester
from src.ingestion.schemas import TelemetryBatch
from src.utils.config import settings

logger = logging.getLogger(__name__)


class IngestionManager:
    """Manages multiple data sources (CSV, Kafka)."""

    def __init__(self) -> None:
        """Initialize ingestion manager."""
        self.csv_ingester = CSVIngester(settings.csv_data_path)
        self.kafka_ingester: Optional[KafkaIngester] = None

        if settings.kafka_enabled:
            self.kafka_ingester = KafkaIngester()
            if self.kafka_ingester.connect():
                logger.info("Kafka ingestion enabled")
            else:
                logger.warning("Kafka ingestion failed to connect, falling back to CSV")
                self.kafka_ingester = None

    def read_csv(self, new_only: bool = True) -> Optional[TelemetryBatch]:
        """Read from CSV source.

        Args:
            new_only: If True, read only new records; otherwise read all

        Returns:
            TelemetryBatch or None
        """
        if new_only:
            return self.csv_ingester.read_new()
        else:
            return self.csv_ingester.read_all()

    def read_kafka(self, timeout_ms: int = 1000) -> Optional[TelemetryBatch]:
        """Read from Kafka source.

        Args:
            timeout_ms: Timeout in milliseconds

        Returns:
            TelemetryBatch or None
        """
        if not self.kafka_ingester:
            logger.debug("Kafka ingester not available")
            return None

        return self.kafka_ingester.read_batch(timeout_ms=timeout_ms)

    def read_batch(self, prefer_kafka: bool = True) -> Optional[TelemetryBatch]:
        """Read a batch of telemetry data.

        Attempts to read from preferred source, falls back if unavailable.

        Args:
            prefer_kafka: If True, try Kafka first; otherwise try CSV first

        Returns:
            TelemetryBatch with telemetry records or None
        """
        if prefer_kafka and self.kafka_ingester:
            batch = self.read_kafka()
            if batch:
                return batch
            # Fall back to CSV
            logger.debug("Kafka returned no data, falling back to CSV")

        return self.read_csv(new_only=True)

    def cleanup(self) -> None:
        """Cleanup resources."""
        if self.kafka_ingester:
            self.kafka_ingester.disconnect()
            logger.info("Ingestion manager cleaned up")
