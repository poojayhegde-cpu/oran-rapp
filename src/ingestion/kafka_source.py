"""Kafka data source for telemetry ingestion."""

import json
import logging
from typing import Optional

from kafka import KafkaConsumer
from kafka.errors import KafkaError
from pydantic import ValidationError

from src.ingestion.schemas import RANTelemetryMetrics, TelemetryBatch
from src.utils.config import settings

logger = logging.getLogger(__name__)


class KafkaIngester:
    """Ingests telemetry from Kafka topics."""

    def __init__(
        self,
        bootstrap_servers: str = settings.kafka_bootstrap_servers,
        topic: str = settings.kafka_topic_telemetry,
        group_id: str = settings.kafka_group_id,
    ) -> None:
        """Initialize Kafka ingester.

        Args:
            bootstrap_servers: Kafka bootstrap servers
            topic: Kafka topic to consume from
            group_id: Consumer group ID
        """
        self.bootstrap_servers = bootstrap_servers.split(",")
        self.topic = topic
        self.group_id = group_id
        self.consumer: Optional[KafkaConsumer] = None

    def connect(self) -> bool:
        """Establish connection to Kafka broker.

        Returns:
            True if connected successfully, False otherwise
        """
        try:
            self.consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset="latest",
                enable_auto_commit=True,
                session_timeout_ms=30000,
            )
            logger.info(
                f"Connected to Kafka topic '{self.topic}' on {self.bootstrap_servers}"
            )
            return True
        except KafkaError as e:
            logger.error(f"Failed to connect to Kafka: {e}")
            return False

    def disconnect(self) -> None:
        """Close Kafka connection."""
        if self.consumer:
            try:
                self.consumer.close()
                logger.info("Kafka connection closed")
            except Exception as e:
                logger.error(f"Error closing Kafka connection: {e}")

    def read_batch(self, timeout_ms: int = 1000) -> Optional[TelemetryBatch]:
        """Read a batch of messages from Kafka.

        Args:
            timeout_ms: Timeout in milliseconds

        Returns:
            TelemetryBatch with records or None if no messages
        """
        if not self.consumer:
            logger.warning("Kafka consumer not connected")
            return None

        try:
            messages = self.consumer.poll(timeout_ms=timeout_ms)
            records = []
            validation_errors = []

            for topic_partition, msg_list in messages.items():
                for msg in msg_list:
                    try:
                        # Parse JSON message
                        data = msg.value
                        metrics = RANTelemetryMetrics(**data)
                        records.append(metrics)
                    except ValidationError as e:
                        validation_errors.append((msg.offset, str(e)))
                        logger.warning(f"Validation error at offset {msg.offset}: {e}")
                    except Exception as e:
                        logger.error(f"Error processing Kafka message: {e}")

            if records:
                logger.info(
                    f"Read {len(records)} records from Kafka "
                    f"({len(validation_errors)} errors)"
                )
                return TelemetryBatch(records=records, source="kafka")
            else:
                logger.debug("No messages received from Kafka")
                return None

        except KafkaError as e:
            logger.error(f"Error reading from Kafka: {e}")
            return None

    def __enter__(self) -> "KafkaIngester":
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        """Context manager exit."""
        self.disconnect()
