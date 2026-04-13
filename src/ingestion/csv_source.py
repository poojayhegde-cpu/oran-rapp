"""CSV data source for telemetry ingestion."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
from pydantic import ValidationError

from src.ingestion.schemas import RANTelemetryMetrics, TelemetryBatch

logger = logging.getLogger(__name__)


class CSVIngester:
    """Ingests telemetry from CSV files."""

    def __init__(self, csv_path: str) -> None:
        """Initialize CSV ingester.

        Args:
            csv_path: Path to CSV file
        """
        self.csv_path = Path(csv_path)
        self._last_row_count = 0

    def read_all(self) -> Optional[TelemetryBatch]:
        """Read all records from CSV file.

        Returns:
            TelemetryBatch with all records or None if file doesn't exist
        """
        if not self.csv_path.exists():
            logger.warning(f"CSV file not found: {self.csv_path}")
            return None

        try:
            df = pd.read_csv(self.csv_path)
            logger.info(f"Read {len(df)} records from {self.csv_path}")
            return self._dataframe_to_batch(df)
        except Exception as e:
            logger.error(f"Error reading CSV: {e}")
            return None

    def read_new(self) -> Optional[TelemetryBatch]:
        """Read only new records since last read (delta).

        Returns:
            TelemetryBatch with new records or None
        """
        if not self.csv_path.exists():
            logger.warning(f"CSV file not found: {self.csv_path}")
            return None

        try:
            df = pd.read_csv(self.csv_path)
            current_row_count = len(df)

            if current_row_count > self._last_row_count:
                new_df = df[self._last_row_count :]
                self._last_row_count = current_row_count
                logger.info(f"Read {len(new_df)} new records from {self.csv_path}")
                return self._dataframe_to_batch(new_df)
            else:
                logger.debug("No new records in CSV")
                return None
        except Exception as e:
            logger.error(f"Error reading CSV: {e}")
            return None

    def _dataframe_to_batch(self, df: pd.DataFrame) -> TelemetryBatch:
        """Convert DataFrame to TelemetryBatch.

        Args:
            df: Pandas DataFrame with telemetry data

        Returns:
            TelemetryBatch object

        Raises:
            ValueError: If data validation fails
        """
        records = []
        validation_errors = []

        for idx, row in df.iterrows():
            try:
                # Convert timestamp if it's a string
                timestamp = row.get("timestamp")
                if isinstance(timestamp, str):
                    timestamp = datetime.fromisoformat(timestamp)

                # Create metrics object
                metrics = RANTelemetryMetrics(
                    timestamp=timestamp,
                    cell_id=str(row.get("cell_id", "unknown")),
                    du_id=str(row.get("du_id", "unknown")),
                    prb_usage=float(row.get("prb_usage", 0.0)),
                    cqi_avg=float(row.get("cqi_avg", 0.0)),
                    rsrp_avg=float(row.get("rsrp_avg", -100.0)),
                    sinr_avg=float(row.get("sinr_avg", 0.0)),
                    rlc_dl_throughput_mbps=float(
                        row.get("rlc_dl_throughput_mbps", 0.0)
                    ),
                    rlc_ul_throughput_mbps=float(
                        row.get("rlc_ul_throughput_mbps", 0.0)
                    ),
                    rlc_dl_delay_ms=float(row.get("rlc_dl_delay_ms", 0.0)),
                    rlc_ul_delay_ms=float(row.get("rlc_ul_delay_ms", 0.0)),
                    mac_dl_harq_retx=float(row.get("mac_dl_harq_retx", 0.0)),
                    mac_ul_harq_retx=float(row.get("mac_ul_harq_retx", 0.0)),
                    active_ues=int(row.get("active_ues", 0)),
                    ue_connect_success_rate=float(
                        row.get("ue_connect_success_rate", 100.0)
                    ),
                    ul_traffic_volume_gb=float(row.get("ul_traffic_volume_gb", 0.0)),
                    dl_traffic_volume_gb=float(row.get("dl_traffic_volume_gb", 0.0)),
                )
                records.append(metrics)
            except ValidationError as e:
                validation_errors.append((idx, str(e)))
                logger.warning(f"Validation error at row {idx}: {e}")

        if validation_errors:
            logger.warning(
                f"Skipped {len(validation_errors)} records due to validation errors"
            )

        return TelemetryBatch(records=records, source="csv")
