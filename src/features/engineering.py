"""Feature engineering for RAN telemetry."""

import logging
from typing import Optional

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """Extracts derived features from raw telemetry."""

    @staticmethod
    def extract_rate_features(df: pd.DataFrame, window_size: int = 3) -> pd.DataFrame:
        """Extract rate of change features.

        Args:
            df: DataFrame with telemetry data
            window_size: Window size for rate calculation

        Returns:
            DataFrame with additional rate features
        """
        df_extracted = df.copy()
        df_extracted = df_extracted.sort_values("timestamp")

        # Rate of change for key metrics
        for column in [
            "prb_usage",
            "rlc_dl_throughput_mbps",
            "rlc_ul_throughput_mbps",
            "active_ues",
        ]:
            if column in df_extracted.columns:
                # Calculate rate of change
                df_extracted[f"{column}_rate"] = (
                    df_extracted[column].diff().rolling(window=window_size).mean()
                )

        logger.debug(f"Extracted rate features with window {window_size}")
        return df_extracted

    @staticmethod
    def extract_ratio_features(df: pd.DataFrame) -> pd.DataFrame:
        """Extract ratio-based features.

        Args:
            df: DataFrame with telemetry data

        Returns:
            DataFrame with additional ratio features
        """
        df_extracted = df.copy()

        # DL to UL ratio
        if "rlc_dl_throughput_mbps" in df_extracted.columns and "rlc_ul_throughput_mbps" in df_extracted.columns:
            df_extracted["dl_ul_throughput_ratio"] = (
                df_extracted["rlc_dl_throughput_mbps"]
                / (df_extracted["rlc_ul_throughput_mbps"] + 1e-6)
            )

        # DL to UL latency ratio
        if "rlc_dl_delay_ms" in df_extracted.columns and "rlc_ul_delay_ms" in df_extracted.columns:
            df_extracted["dl_ul_latency_ratio"] = (
                df_extracted["rlc_dl_delay_ms"]
                / (df_extracted["rlc_ul_delay_ms"] + 1e-6)
            )

        # HARQ retransmission average
        if "mac_dl_harq_retx" in df_extracted.columns and "mac_ul_harq_retx" in df_extracted.columns:
            df_extracted["avg_harq_retx"] = (
                df_extracted["mac_dl_harq_retx"] + df_extracted["mac_ul_harq_retx"]
            ) / 2

        # QoE score (quality of experience)
        if all(
            col in df_extracted.columns
            for col in ["cqi_avg", "rlc_dl_delay_ms", "mac_dl_harq_retx"]
        ):
            df_extracted["qoe_score"] = (
                (df_extracted["cqi_avg"] / 15.0) * 0.4
                + (1 - df_extracted["rlc_dl_delay_ms"] / 100.0) * 0.4
                + (1 - df_extracted["mac_dl_harq_retx"] / 100.0) * 0.2
            ).clip(0, 1)

        logger.debug("Extracted ratio features")
        return df_extracted

    @staticmethod
    def extract_window_features(
        df: pd.DataFrame, window_sizes: list[int] = [3, 5, 10]
    ) -> pd.DataFrame:
        """Extract rolling window statistics.

        Args:
            df: DataFrame with telemetry data
            window_sizes: List of window sizes for rolling statistics

        Returns:
            DataFrame with window statistics
        """
        df_extracted = df.copy()
        df_extracted = df_extracted.sort_values("timestamp")

        columns_to_aggregate = [
            "prb_usage",
            "cqi_avg",
            "rsrp_avg",
            "sinr_avg",
            "rlc_dl_throughput_mbps",
        ]

        for col in columns_to_aggregate:
            if col in df_extracted.columns:
                for window in window_sizes:
                    # Rolling mean
                    df_extracted[f"{col}_mean_{window}"] = (
                        df_extracted[col].rolling(window=window, min_periods=1).mean()
                    )
                    # Rolling std
                    df_extracted[f"{col}_std_{window}"] = (
                        df_extracted[col].rolling(window=window, min_periods=1).std()
                    )
                    # Rolling min/max
                    df_extracted[f"{col}_min_{window}"] = (
                        df_extracted[col].rolling(window=window, min_periods=1).min()
                    )
                    df_extracted[f"{col}_max_{window}"] = (
                        df_extracted[col].rolling(window=window, min_periods=1).max()
                    )

        logger.debug(f"Extracted window features for windows {window_sizes}")
        return df_extracted


class TimeSmoother:
    """Applies smoothing to time series data."""

    @staticmethod
    def moving_average(series: pd.Series, window: int = 3) -> pd.Series:
        """Simple moving average smoothing.

        Args:
            series: Time series to smooth
            window: Window size

        Returns:
            Smoothed series
        """
        return series.rolling(window=window, min_periods=1).mean()

    @staticmethod
    def exponential_smoothing(series: pd.Series, alpha: float = 0.3) -> pd.Series:
        """Exponential smoothing (EMA).

        Args:
            series: Time series to smooth
            alpha: Smoothing factor [0, 1]

        Returns:
            Smoothed series
        """
        return series.ewm(span=int(1 / (1 - alpha)), adjust=False).mean()

    @staticmethod
    def savitzky_golay(series: pd.Series, window: int = 5, order: int = 2) -> pd.Series:
        """Savitzky-Golay filtering for preserving peaks.

        Args:
            series: Time series to smooth
            window: Window size (must be odd and > order)
            order: Polynomial order

        Returns:
            Smoothed series
        """
        from scipy.signal import savgol_filter

        if len(series) < window:
            return series

        # Ensure window is odd
        if window % 2 == 0:
            window += 1

        # Pad series to handle edges
        padded = np.pad(series.values, window // 2, mode="edge")
        smoothed = savgol_filter(padded, window, order)
        return pd.Series(smoothed[window // 2 : -window // 2], index=series.index)

    @staticmethod
    def apply_smoothing(df: pd.DataFrame, method: str = "ema", **kwargs) -> pd.DataFrame:
        """Apply smoothing to multiple columns.

        Args:
            df: DataFrame with time series
            method: Smoothing method ('ma', 'ema', 'savgol')
            **kwargs: Additional arguments for smoothing function

        Returns:
            DataFrame with smoothed columns
        """
        df_smoothed = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        smoother_fn = {
            "ma": TimeSmoother.moving_average,
            "ema": TimeSmoother.exponential_smoothing,
            "savgol": TimeSmoother.savitzky_golay,
        }.get(method, TimeSmoother.exponential_smoothing)

        for col in numeric_cols:
            if col not in ["active_ues"]:  # Skip count columns
                df_smoothed[f"{col}_smoothed"] = smoother_fn(df[col], **kwargs)

        logger.debug(f"Applied {method} smoothing to {len(numeric_cols)} columns")
        return df_smoothed
