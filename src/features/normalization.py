"""Feature normalization for RAN telemetry."""

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class FeatureNormalizer:
    """Normalizes telemetry features to standard ranges."""

    # Define normalization ranges for each metric
    # Format: (min_value, max_value)
    NORMALIZATION_RANGES = {
        "prb_usage": (0.0, 100.0),
        "cqi_avg": (0.0, 15.0),
        "rsrp_avg": (-140.0, -30.0),
        "sinr_avg": (-20.0, 40.0),
        "rlc_dl_throughput_mbps": (0.0, 500.0),
        "rlc_ul_throughput_mbps": (0.0, 500.0),
        "rlc_dl_delay_ms": (0.0, 100.0),
        "rlc_ul_delay_ms": (0.0, 100.0),
        "mac_dl_harq_retx": (0.0, 100.0),
        "mac_ul_harq_retx": (0.0, 100.0),
        "active_ues": (0.0, 10000.0),
        "ue_connect_success_rate": (0.0, 100.0),
        "ul_traffic_volume_gb": (0.0, 1000.0),
        "dl_traffic_volume_gb": (0.0, 1000.0),
    }

    def __init__(self, ranges: dict[str, tuple[float, float]] | None = None) -> None:
        """Initialize normalizer.

        Args:
            ranges: Optional custom normalization ranges
        """
        self.ranges = ranges or self.NORMALIZATION_RANGES

    def normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize features to [0, 1] range using min-max scaling.

        Args:
            df: DataFrame with raw telemetry

        Returns:
            DataFrame with normalized features
        """
        normalized_df = df.copy()

        for column, (min_val, max_val) in self.ranges.items():
            if column in normalized_df.columns:
                # Min-max scaling: (x - min) / (max - min)
                normalized_df[f"{column}_normalized"] = (
                    (normalized_df[column] - min_val) / (max_val - min_val)
                ).clip(0, 1)

        logger.debug(f"Normalized {len(self.ranges)} features")
        return normalized_df

    def denormalize(self, value: float, feature: str) -> float:
        """Convert normalized value back to original scale.

        Args:
            value: Normalized value [0, 1]
            feature: Feature name

        Returns:
            Denormalized value
        """
        if feature not in self.ranges:
            logger.warning(f"Feature {feature} not in normalization ranges")
            return value

        min_val, max_val = self.ranges[feature]
        return value * (max_val - min_val) + min_val


class FeatureScaler:
    """Scales features using standardization (z-score)."""

    def __init__(self) -> None:
        """Initialize scaler."""
        self.means: dict[str, float] = {}
        self.stds: dict[str, float] = {}
        self.fitted = False

    def fit(self, df: pd.DataFrame, features: list[str] | None = None) -> None:
        """Fit scaler on data.

        Args:
            df: Training DataFrame
            features: List of features to scale (default: all numeric)
        """
        if features is None:
            features = df.select_dtypes(include=[np.number]).columns.tolist()

        for feature in features:
            self.means[feature] = df[feature].mean()
            self.stds[feature] = df[feature].std()

        self.fitted = True
        logger.info(f"Fitted scaler on {len(features)} features")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform features using standardization.

        Args:
            df: DataFrame to transform

        Returns:
            DataFrame with scaled features
        """
        if not self.fitted:
            logger.warning("Scaler not fitted, fitting on provided data")
            self.fit(df)

        scaled_df = df.copy()

        for feature, mean in self.means.items():
            if feature in scaled_df.columns:
                std = self.stds[feature]
                if std > 0:
                    scaled_df[f"{feature}_scaled"] = (scaled_df[feature] - mean) / std
                else:
                    scaled_df[f"{feature}_scaled"] = 0.0

        logger.debug(f"Scaled {len(self.means)} features")
        return scaled_df

    def fit_transform(self, df: pd.DataFrame, features: list[str] | None = None) -> pd.DataFrame:
        """Fit and transform in one step.

        Args:
            df: DataFrame to fit and transform
            features: List of features to scale

        Returns:
            DataFrame with scaled features
        """
        self.fit(df, features)
        return self.transform(df)
