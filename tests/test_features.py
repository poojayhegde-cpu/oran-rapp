"""Tests for feature engineering module."""

import numpy as np
import pandas as pd
import pytest

from src.features.engineering import FeatureExtractor, TimeSmoother
from src.features.normalization import FeatureNormalizer, FeatureScaler
from src.features.pipeline import FeaturePipeline


@pytest.fixture
def sample_telemetry_df() -> pd.DataFrame:
    """Create sample telemetry DataFrame."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-15 10:00:00", periods=20, freq="1min"),
            "cell_id": ["cell001"] * 20,
            "du_id": ["du001"] * 20,
            "prb_usage": np.random.uniform(60, 90, 20),
            "cqi_avg": np.random.uniform(8, 12, 20),
            "rsrp_avg": np.random.uniform(-90, -80, 20),
            "sinr_avg": np.random.uniform(8, 15, 20),
            "rlc_dl_throughput_mbps": np.random.uniform(200, 300, 20),
            "rlc_ul_throughput_mbps": np.random.uniform(150, 250, 20),
            "rlc_dl_delay_ms": np.random.uniform(10, 25, 20),
            "rlc_ul_delay_ms": np.random.uniform(15, 30, 20),
            "mac_dl_harq_retx": np.random.uniform(1, 5, 20),
            "mac_ul_harq_retx": np.random.uniform(1, 5, 20),
            "active_ues": np.random.randint(100, 200, 20),
            "ue_connect_success_rate": np.random.uniform(95, 99, 20),
            "ul_traffic_volume_gb": np.random.uniform(5, 15, 20),
            "dl_traffic_volume_gb": np.random.uniform(30, 60, 20),
        }
    )


class TestFeatureNormalizer:
    """Test feature normalization."""

    def test_normalization_range(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test that normalized values are in [0, 1] range."""
        normalizer = FeatureNormalizer()
        normalized = normalizer.normalize(sample_telemetry_df)

        for col in normalizer.ranges.keys():
            normalized_col = f"{col}_normalized"
            if normalized_col in normalized.columns:
                assert normalized[normalized_col].min() >= 0
                assert normalized[normalized_col].max() <= 1

    def test_denormalization(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test denormalization accuracy."""
        normalizer = FeatureNormalizer()
        original_value = sample_telemetry_df["prb_usage"].iloc[0]

        # Normalize and denormalize
        normalized = normalizer.normalize(sample_telemetry_df)
        norm_value = normalized["prb_usage_normalized"].iloc[0]
        denorm_value = normalizer.denormalize(norm_value, "prb_usage")

        assert np.isclose(denorm_value, original_value, rtol=1e-5)


class TestFeatureExtractor:
    """Test feature extraction."""

    def test_rate_features(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test rate of change feature extraction."""
        extracted = FeatureExtractor.extract_rate_features(sample_telemetry_df)

        # Check that rate features exist
        assert "prb_usage_rate" in extracted.columns
        assert "rlc_dl_throughput_mbps_rate" in extracted.columns

    def test_ratio_features(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test ratio feature extraction."""
        extracted = FeatureExtractor.extract_ratio_features(sample_telemetry_df)

        # Check that ratio features exist
        assert "dl_ul_throughput_ratio" in extracted.columns
        assert "qoe_score" in extracted.columns

        # QoE should be in [0, 1]
        assert extracted["qoe_score"].min() >= 0
        assert extracted["qoe_score"].max() <= 1

    def test_window_features(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test window feature extraction."""
        extracted = FeatureExtractor.extract_window_features(
            sample_telemetry_df, window_sizes=[3, 5]
        )

        # Check rolling statistics
        assert "prb_usage_mean_3" in extracted.columns
        assert "prb_usage_std_3" in extracted.columns
        assert "prb_usage_min_5" in extracted.columns
        assert "prb_usage_max_5" in extracted.columns


class TestTimeSmoother:
    """Test time series smoothing."""

    def test_moving_average(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test moving average smoothing."""
        smoothed = TimeSmoother.moving_average(sample_telemetry_df["prb_usage"], window=3)

        # Smoothed series should have less variance
        assert smoothed.std() <= sample_telemetry_df["prb_usage"].std()

    def test_exponential_smoothing(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test exponential smoothing."""
        smoothed = TimeSmoother.exponential_smoothing(
            sample_telemetry_df["prb_usage"], alpha=0.3
        )

        # Should not have NaN values
        assert not smoothed.isna().any()

    def test_apply_smoothing(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test smoothing across multiple columns."""
        smoothed = TimeSmoother.apply_smoothing(sample_telemetry_df, method="ema")

        # Check that smoothed columns exist
        assert "prb_usage_smoothed" in smoothed.columns
        assert "cqi_avg_smoothed" in smoothed.columns


class TestFeatureScaler:
    """Test feature scaling (standardization)."""

    def test_fit_transform(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test fit and transform."""
        scaler = FeatureScaler()
        scaled = scaler.fit_transform(sample_telemetry_df)

        # Check scaled columns
        assert "prb_usage_scaled" in scaled.columns

        # Scaled values should have mean ~0 and std ~1
        scaled_values = scaled["prb_usage_scaled"].dropna()
        assert np.isclose(scaled_values.mean(), 0, atol=1e-10)
        assert np.isclose(scaled_values.std(), 1, atol=1e-1)

    def test_fit_then_transform(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test fit then transform separately."""
        scaler = FeatureScaler()
        scaler.fit(sample_telemetry_df)

        scaled = scaler.transform(sample_telemetry_df)
        assert "prb_usage_scaled" in scaled.columns


class TestFeaturePipeline:
    """Test complete feature pipeline."""

    def test_pipeline_transform(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test pipeline transformation."""
        pipeline = FeaturePipeline(
            normalize=True, scale=True, extract_advanced=True, smooth=True
        )
        transformed = pipeline.fit_transform(sample_telemetry_df)

        # Should have more columns than original
        assert len(transformed.columns) > len(sample_telemetry_df.columns)

        # Check for derived features
        assert any("normalized" in col for col in transformed.columns)
        assert any("scaled" in col for col in transformed.columns)
        assert any("rate" in col for col in transformed.columns)

    def test_pipeline_fit_transform(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test pipeline fit_transform."""
        pipeline = FeaturePipeline()
        transformed = pipeline.fit_transform(sample_telemetry_df)

        # Second transform should work with fitted parameters
        transformed2 = pipeline.transform(sample_telemetry_df.iloc[:5])
        assert len(transformed2) == 5

    def test_get_feature_names(self, sample_telemetry_df: pd.DataFrame) -> None:
        """Test getting feature names."""
        pipeline = FeaturePipeline()
        feature_names = pipeline.get_feature_names(sample_telemetry_df)

        assert len(feature_names) > 0
        assert "timestamp" in feature_names or "cell_id" in feature_names
