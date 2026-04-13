"""Feature processing pipeline."""

import logging
from typing import Optional

import pandas as pd

from src.features.engineering import FeatureExtractor, TimeSmoother
from src.features.normalization import FeatureNormalizer, FeatureScaler

logger = logging.getLogger(__name__)


class FeaturePipeline:
    """Unified feature engineering pipeline."""

    def __init__(
        self,
        normalize: bool = True,
        scale: bool = True,
        extract_advanced: bool = True,
        smooth: bool = True,
        smooth_method: str = "ema",
    ) -> None:
        """Initialize feature pipeline.

        Args:
            normalize: Apply min-max normalization
            scale: Apply standardization (z-score)
            extract_advanced: Extract derived features
            smooth: Apply time series smoothing
            smooth_method: Smoothing method ('ma', 'ema', 'savgol')
        """
        self.normalize = normalize
        self.scale = scale
        self.extract_advanced = extract_advanced
        self.smooth = smooth
        self.smooth_method = smooth_method

        self.normalizer = FeatureNormalizer() if normalize else None
        self.scaler = FeatureScaler() if scale else None
        self.fitted = False

    def fit(self, df: pd.DataFrame) -> "FeaturePipeline":
        """Fit pipeline on training data.

        Args:
            df: Training DataFrame

        Returns:
            Self for chaining
        """
        if self.scaler:
            numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
            self.scaler.fit(df, numeric_cols)

        self.fitted = True
        logger.info("Feature pipeline fitted")
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform data through pipeline.

        Args:
            df: DataFrame to transform

        Returns:
            Transformed DataFrame with all features
        """
        df_transformed = df.copy()

        # Convert timestamp to datetime if string
        if "timestamp" in df_transformed.columns:
            if not pd.api.types.is_datetime64_any_dtype(df_transformed["timestamp"]):
                df_transformed["timestamp"] = pd.to_datetime(df_transformed["timestamp"])

        # Extract advanced features
        if self.extract_advanced:
            df_transformed = FeatureExtractor.extract_rate_features(df_transformed)
            df_transformed = FeatureExtractor.extract_ratio_features(df_transformed)
            df_transformed = FeatureExtractor.extract_window_features(df_transformed)
            logger.debug("Applied advanced feature extraction")

        # Apply smoothing
        if self.smooth:
            df_transformed = TimeSmoother.apply_smoothing(
                df_transformed, method=self.smooth_method
            )

        # Normalize
        if self.normalize:
            df_transformed = self.normalizer.normalize(df_transformed)
            logger.debug("Applied normalization")

        # Scale (standardize)
        if self.scale:
            if not self.fitted:
                self.fit(df_transformed)
            df_transformed = self.scaler.transform(df_transformed)
            logger.debug("Applied scaling")

        logger.info(f"Transformed data with {df_transformed.shape[1]} features")
        return df_transformed

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fit and transform in one step.

        Args:
            df: DataFrame to fit and transform

        Returns:
            Transformed DataFrame
        """
        return self.fit(df).transform(df)

    def get_feature_names(self, base_df: pd.DataFrame) -> list[str]:
        """Get all feature names after transformation.

        Args:
            base_df: Sample DataFrame to analyze

        Returns:
            List of feature names produced by pipeline
        """
        # Transform a sample to get feature names
        sample_transformed = self.transform(base_df.head())
        return sample_transformed.columns.tolist()
