"""Tests for data ingestion module."""

import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from src.ingestion.csv_source import CSVIngester
from src.ingestion.schemas import RANTelemetryMetrics, TelemetryBatch


@pytest.fixture
def sample_csv_data() -> str:
    """Create sample CSV file for testing."""
    csv_content = """timestamp,cell_id,du_id,prb_usage,cqi_avg,rsrp_avg,sinr_avg,rlc_dl_throughput_mbps,rlc_ul_throughput_mbps,rlc_dl_delay_ms,rlc_ul_delay_ms,mac_dl_harq_retx,mac_ul_harq_retx,active_ues,ue_connect_success_rate,ul_traffic_volume_gb,dl_traffic_volume_gb
2024-01-15T10:00:00,cell001,du001,72.5,10.2,-85.0,12.5,250.0,180.0,15.0,20.0,2.5,3.0,150,98.5,10.5,45.2
2024-01-15T10:01:00,cell001,du001,75.3,10.1,-84.5,13.2,255.0,185.0,14.8,19.5,2.3,2.8,152,98.7,10.6,45.8
"""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(csv_content)
        return f.name


class TestCSVIngester:
    """Test CSV ingestion."""

    def test_read_all_success(self, sample_csv_data: str) -> None:
        """Test reading all records from CSV."""
        ingester = CSVIngester(sample_csv_data)
        batch = ingester.read_all()

        assert batch is not None
        assert len(batch.records) == 2
        assert batch.source == "csv"
        assert batch.records[0].cell_id == "cell001"
        assert batch.records[0].prb_usage == 72.5

    def test_read_new(self, sample_csv_data: str) -> None:
        """Test reading only new records."""
        ingester = CSVIngester(sample_csv_data)

        # First read
        batch1 = ingester.read_new()
        assert batch1 is not None
        assert len(batch1.records) == 2

        # Second read without changes
        batch2 = ingester.read_new()
        assert batch2 is None

    def test_read_nonexistent_file(self) -> None:
        """Test reading non-existent file."""
        ingester = CSVIngester("/nonexistent/file.csv")
        batch = ingester.read_all()

        assert batch is None

    def test_metrics_validation(self, sample_csv_data: str) -> None:
        """Test that metrics are properly validated."""
        ingester = CSVIngester(sample_csv_data)
        batch = ingester.read_all()

        assert batch is not None
        for record in batch.records:
            assert isinstance(record, RANTelemetryMetrics)
            assert 0 <= record.prb_usage <= 100
            assert 0 <= record.cqi_avg <= 15
            assert -140 <= record.rsrp_avg <= -30

    def test_batch_structure(self, sample_csv_data: str) -> None:
        """Test TelemetryBatch structure."""
        ingester = CSVIngester(sample_csv_data)
        batch = ingester.read_all()

        assert batch is not None
        assert isinstance(batch, TelemetryBatch)
        assert isinstance(batch.records, list)
        assert batch.source == "csv"

    def cleanup(self, sample_csv_data: str) -> None:
        """Cleanup temporary files."""
        Path(sample_csv_data).unlink(missing_ok=True)
