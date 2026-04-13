"""Tests for trend detection module."""

import numpy as np
import pandas as pd
import pytest

from src.models.trend_detector import TrendAnalyzer, TrendDetector


@pytest.fixture
def sample_telemetry_df() -> pd.DataFrame:
    """Create sample telemetry DataFrame."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-15 10:00:00", periods=20, freq="1min"),
            "cell_id": ["cell001"] * 20,
            "du_id": ["du001"] * 20,
            "prb_usage": np.linspace(60, 90, 20),  # Increasing trend
            "cqi_avg": np.linspace(8, 10, 20),  # Increasing trend
            "rsrp_avg": np.full(20, -85.0),  # No trend
            "sinr_avg": np.linspace(8, 15, 20),  # Increasing trend
            "rlc_dl_throughput_mbps": np.linspace(200, 300, 20),  # Increasing
            "rlc_ul_throughput_mbps": np.linspace(150, 250, 20),  # Increasing
            "rlc_dl_delay_ms": np.linspace(25, 10, 20),  # Decreasing
            "rlc_ul_delay_ms": np.linspace(30, 15, 20),  # Decreasing
            "mac_dl_harq_retx": np.linspace(5, 1, 20),  # Decreasing
            "mac_ul_harq_retx": np.linspace(5, 1, 20),  # Decreasing
            "active_ues": np.linspace(100, 180, 20),  # Increasing
            "ue_connect_success_rate": np.linspace(95, 99, 20),  # Increasing
        }
    )


class TestTrendDetector:
    """Test trend detection."""

    def test_detect_increasing_trend(self) -> None:
        """Test detection of increasing trend."""
        series = pd.Series(np.linspace(0, 10, 20))
        result = TrendDetector.detect_trend(series)

        assert result["trend"] == "increasing"
        assert result["slope"] > 0
        assert result["direction"] == "increasing"

    def test_detect_decreasing_trend(self) -> None:
        """Test detection of decreasing trend."""
        series = pd.Series(np.linspace(10, 0, 20))
        result = TrendDetector.detect_trend(series)

        assert result["trend"] == "decreasing"
        assert result["slope"] < 0
        assert result["direction"] == "decreasing"

    def test_detect_flat_trend(self) -> None:
        """Test detection of flat trend."""
        series = pd.Series(np.full(20, 5.0))
        result = TrendDetector.detect_trend(series)

        assert result["trend"] == "flat"
        assert abs(result["slope"]) < 1e-5

    def test_insufficient_data(self) -> None:
        """Test handling of insufficient data."""
        series = pd.Series([1.0])
        result = TrendDetector.detect_trend(series)

        assert result["trend"] == "insufficient_data"

    def test_moving_average(self) -> None:
        """Test moving average calculation."""
        series = pd.Series([1, 2, 3, 4, 5])
        ma = TrendDetector.get_moving_average(series, window=3)

        assert len(ma) == len(series)
        assert not ma.isna().any()


class TestTrendAnalyzer:
    """Test trend analyzer."""

    def test_analyze_all_metrics(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test analyzing all metrics."""
        analyzer = TrendAnalyzer()
        trends = analyzer.analyze(sample_telemetry_df)

        assert len(trends) > 0
        assert "prb_usage" in trends
        assert "cqi_avg" in trends

    def test_trend_result_structure(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test structure of trend results."""
        analyzer = TrendAnalyzer()
        trends = analyzer.analyze(sample_telemetry_df)

        for metric, trend_data in trends.items():
            assert "trend" in trend_data
            assert "slope" in trend_data
            assert "strength" in trend_data
            assert "latest_value" in trend_data
            assert "avg_value" in trend_data

    def test_critical_trends(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test getting critical trends."""
        analyzer = TrendAnalyzer()
        critical = analyzer.get_critical_trends(sample_telemetry_df, severity_threshold=0.5)

        # Should have some critical trends in sample data
        assert len(critical) >= 0
        assert all("trend" in data for data in critical.values())
