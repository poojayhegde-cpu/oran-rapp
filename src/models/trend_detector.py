"""Simple trend detection for RAN telemetry."""

import logging
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)


class TrendDetector:
    """Detects trends in RAN telemetry metrics."""

    @staticmethod
    def detect_trend(series: pd.Series) -> dict:
        """Detect trend direction and magnitude using linear regression.

        Args:
            series: Time series to analyze

        Returns:
            Dictionary with trend analysis results
        """
        if len(series) < 2 or series.isna().all():
            return {
                "trend": "insufficient_data",
                "slope": 0.0,
                "direction": "flat",
                "strength": 0.0,
            }

        # Remove NaN values
        valid_series = series.dropna()
        if len(valid_series) < 2:
            return {
                "trend": "insufficient_data",
                "slope": 0.0,
                "direction": "flat",
                "strength": 0.0,
            }

        # Prepare data for linear regression
        X = np.arange(len(valid_series)).reshape(-1, 1)
        y = valid_series.values

        # Fit linear regression
        model = LinearRegression()
        model.fit(X, y)
        slope = float(model.coef_[0])

        # Calculate R² as strength measure
        r_squared = float(model.score(X, y))
        strength = abs(r_squared)

        # Determine direction
        if abs(slope) < 1e-6:
            direction = "flat"
        elif slope > 0:
            direction = "increasing"
        else:
            direction = "decreasing"

        return {
            "trend": direction,
            "slope": slope,
            "direction": direction,
            "strength": strength,
            "r_squared": r_squared,
        }

    @staticmethod
    def detect_anomaly_simple(value: float, moving_avg: float, threshold: float = 2.0) -> bool:
        """Simple anomaly detection based on deviation from moving average.

        Args:
            value: Current value
            moving_avg: Moving average baseline
            threshold: Deviation threshold (std deviations)

        Returns:
            True if value is anomalous
        """
        deviation = abs(value - moving_avg)
        return deviation > threshold * max(abs(moving_avg) * 0.1, 1.0)

    @staticmethod
    def get_moving_average(series: pd.Series, window: int = 3) -> pd.Series:
        """Calculate moving average.

        Args:
            series: Time series
            window: Window size

        Returns:
            Series with moving average
        """
        return series.rolling(window=window, min_periods=1).mean()


class TrendAnalyzer:
    """Analyzes telemetry for multiple trends across all metrics."""

    METRICS_TO_ANALYZE = [
        "prb_usage",
        "cqi_avg",
        "rsrp_avg",
        "sinr_avg",
        "rlc_dl_throughput_mbps",
        "rlc_ul_throughput_mbps",
        "rlc_dl_delay_ms",
        "rlc_ul_delay_ms",
        "mac_dl_harq_retx",
        "mac_ul_harq_retx",
        "active_ues",
        "ue_connect_success_rate",
    ]

    def __init__(self, window_size: int = 5):
        """Initialize trend analyzer.

        Args:
            window_size: Window for moving average calculations
        """
        self.window_size = window_size

    def analyze(self, df: pd.DataFrame) -> dict:
        """Analyze trends across all metrics.

        Args:
            df: DataFrame with telemetry data

        Returns:
            Dictionary with trend analysis for all metrics
        """
        trends = {}

        for metric in self.METRICS_TO_ANALYZE:
            if metric in df.columns:
                series = df[metric]
                trend_result = TrendDetector.detect_trend(series)
                trends[metric] = {
                    **trend_result,
                    "latest_value": float(series.iloc[-1]) if len(series) > 0 else None,
                    "avg_value": float(series.mean()),
                    "min_value": float(series.min()),
                    "max_value": float(series.max()),
                    "std_value": float(series.std()),
                }

        logger.info(f"Analyzed trends for {len(trends)} metrics")
        return trends

    def get_critical_trends(self, df: pd.DataFrame, severity_threshold: float = 0.5) -> dict:
        """Get only critical/notable trends.

        Args:
            df: DataFrame with telemetry data
            severity_threshold: R² threshold for significance

        Returns:
            Dictionary with significant trends only
        """
        all_trends = self.analyze(df)
        critical = {}

        for metric, trend_data in all_trends.items():
            # Flag trends with strong direction and high R²
            if trend_data["strength"] > severity_threshold and trend_data["trend"] != "flat":
                critical[metric] = trend_data

        logger.info(f"Found {len(critical)} critical trends")
        return critical
