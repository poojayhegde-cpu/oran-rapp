"""FastAPI application for O-RAN rApp."""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.ingestion import IngestionManager
from src.models import TrendAnalyzer
from src.utils.config import settings
from src.utils.logger import get_logger, setup_logging

# Setup logging
setup_logging()
logger = get_logger(__name__)


# Response models
class TrendResult(BaseModel):
    """Trend analysis result."""

    metric: str
    trend: str
    slope: float
    strength: float
    latest_value: float | None
    avg_value: float
    min_value: float
    max_value: float


class TelemetryResponse(BaseModel):
    """Telemetry response."""

    status: str
    records_count: int
    message: str


class HealthCheckResponse(BaseModel):
    """Health check response."""

    status: str
    app_name: str
    version: str


# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="O-RAN Non-RT RIC rApp for telemetry analysis and trend detection",
    version="0.1.0",
)

# Initialize managers
ingestion_manager = IngestionManager()
trend_analyzer = TrendAnalyzer(window_size=settings.anomaly_window_size)

logger.info("FastAPI application initialized")


@app.get("/health", response_model=HealthCheckResponse)
async def health_check() -> dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "version": "0.1.0",
    }


@app.post("/api/v1/telemetry/ingest", response_model=TelemetryResponse)
async def ingest_telemetry() -> dict[str, Any]:
    """Ingest telemetry from configured source (CSV or Kafka).

    Returns:
        Number of ingested records
    """
    try:
        batch = ingestion_manager.read_batch(prefer_kafka=settings.kafka_enabled)

        if not batch:
            logger.warning("No telemetry data received")
            return {
                "status": "no_data",
                "records_count": 0,
                "message": "No telemetry records ingested",
            }

        logger.info(f"Ingested {len(batch.records)} telemetry records from {batch.source}")
        return {
            "status": "success",
            "records_count": len(batch.records),
            "message": f"Successfully ingested {len(batch.records)} records from {batch.source}",
        }
    except Exception as e:
        logger.error(f"Error ingesting telemetry: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/trends")
async def get_trends() -> dict[str, Any]:
    """Get trend analysis for all telemetry metrics.

    Returns:
        Dictionary with trend analysis results
    """
    try:
        # Read telemetry
        batch = ingestion_manager.read_batch(prefer_kafka=settings.kafka_enabled)

        if not batch or not batch.records:
            raise HTTPException(status_code=404, detail="No telemetry data available")

        # Convert to DataFrame
        import pandas as pd

        data = [record.model_dump() for record in batch.records]
        df = pd.DataFrame(data)

        # Analyze trends
        trends = trend_analyzer.analyze(df)

        logger.info(f"Returned trend analysis for {len(trends)} metrics")
        return {
            "status": "success",
            "metrics_analyzed": len(trends),
            "trends": trends,
        }
    except Exception as e:
        logger.error(f"Error analyzing trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/trends/critical")
async def get_critical_trends() -> dict[str, Any]:
    """Get only critical trends (high significance).

    Returns:
        Dictionary with critical trends only
    """
    try:
        # Read telemetry
        batch = ingestion_manager.read_batch(prefer_kafka=settings.kafka_enabled)

        if not batch or not batch.records:
            raise HTTPException(status_code=404, detail="No telemetry data available")

        # Convert to DataFrame
        import pandas as pd

        data = [record.model_dump() for record in batch.records]
        df = pd.DataFrame(data)

        # Analyze critical trends
        critical_trends = trend_analyzer.get_critical_trends(
            df, severity_threshold=settings.agent_alert_threshold
        )

        logger.info(f"Found {len(critical_trends)} critical trends")
        return {
            "status": "success",
            "critical_metrics_count": len(critical_trends),
            "trends": critical_trends,
        }
    except Exception as e:
        logger.error(f"Error analyzing critical trends: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """Cleanup on shutdown."""
    ingestion_manager.cleanup()
    logger.info("Application shutdown complete")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )
