"""Integration tests for the O-RAN rApp."""

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test health check returns 200."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["app_name"] == "oran-rapp"


class TestTelemetryEndpoints:
    """Test telemetry endpoints."""

    def test_ingest_telemetry(self, client):
        """Test ingesting telemetry."""
        response = client.post("/api/v1/telemetry/ingest")
        assert response.status_code in [200, 404]  # 200 if data, 404 if no data
        if response.status_code == 200:
            data = response.json()
            assert "status" in data
            assert "records_count" in data

    def test_get_trends(self, client):
        """Test getting trends."""
        response = client.get("/api/v1/trends")
        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()
            assert "status" in data
            assert "metrics_analyzed" in data
            assert "trends" in data

    def test_get_critical_trends(self, client):
        """Test getting critical trends."""
        response = client.get("/api/v1/trends/critical")
        assert response.status_code in [200, 404]
        if response.status_code == 200:
            data = response.json()
            assert "status" in data
            assert "critical_metrics_count" in data
            assert "trends" in data
