"""Data models for RAN telemetry."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RANTelemetryMetrics(BaseModel):
    """RAN telemetry metrics from gNodeB."""

    timestamp: datetime = Field(..., description="Measurement timestamp")
    cell_id: str = Field(..., description="Cell identifier")
    du_id: str = Field(..., description="Distributed Unit identifier")
    
    # Physical layer metrics
    prb_usage: float = Field(..., ge=0, le=100, description="Physical Resource Block usage %")
    cqi_avg: float = Field(..., ge=0, le=15, description="Channel Quality Indicator average")
    rsrp_avg: float = Field(..., ge=-140, le=-30, description="Reference Signal Received Power dBm")
    sinr_avg: float = Field(..., ge=-20, le=40, description="Signal-to-Interference+Noise Ratio dB")
    
    # RLC layer metrics
    rlc_dl_throughput_mbps: float = Field(..., ge=0, description="RLC DL throughput Mbps")
    rlc_ul_throughput_mbps: float = Field(..., ge=0, description="RLC UL throughput Mbps")
    rlc_dl_delay_ms: float = Field(..., ge=0, description="RLC DL latency ms")
    rlc_ul_delay_ms: float = Field(..., ge=0, description="RLC UL latency ms")
    
    # MAC layer metrics
    mac_dl_harq_retx: float = Field(..., ge=0, le=100, description="MAC DL HARQ retransmission %")
    mac_ul_harq_retx: float = Field(..., ge=0, le=100, description="MAC UL HARQ retransmission %")
    
    # Connection metrics
    active_ues: int = Field(..., ge=0, description="Number of active UEs")
    ue_connect_success_rate: float = Field(..., ge=0, le=100, description="UE connection success %")
    
    # Traffic metrics
    ul_traffic_volume_gb: float = Field(..., ge=0, description="Uplink traffic volume GB")
    dl_traffic_volume_gb: float = Field(..., ge=0, description="Downlink traffic volume GB")

    class Config:
        """Pydantic config."""
        json_schema_extra = {
            "example": {
                "timestamp": "2024-01-15T10:30:00Z",
                "cell_id": "cell001",
                "du_id": "du001",
                "prb_usage": 75.5,
                "cqi_avg": 10.2,
                "rsrp_avg": -85.0,
                "sinr_avg": 12.5,
                "rlc_dl_throughput_mbps": 250.0,
                "rlc_ul_throughput_mbps": 180.0,
                "rlc_dl_delay_ms": 15.0,
                "rlc_ul_delay_ms": 20.0,
                "mac_dl_harq_retx": 2.5,
                "mac_ul_harq_retx": 3.0,
                "active_ues": 150,
                "ue_connect_success_rate": 98.5,
                "ul_traffic_volume_gb": 10.5,
                "dl_traffic_volume_gb": 45.2,
            }
        }


class TelemetryBatch(BaseModel):
    """Batch of telemetry records."""

    records: list[RANTelemetryMetrics] = Field(..., description="List of telemetry records")
    source: str = Field(default="unknown", description="Data source (csv, kafka, api)")

    class Config:
        """Pydantic config."""
        json_schema_extra = {
            "example": {
                "records": [
                    {
                        "timestamp": "2024-01-15T10:30:00Z",
                        "cell_id": "cell001",
                        "du_id": "du001",
                        "prb_usage": 75.5,
                        "cqi_avg": 10.2,
                        "rsrp_avg": -85.0,
                        "sinr_avg": 12.5,
                        "rlc_dl_throughput_mbps": 250.0,
                        "rlc_ul_throughput_mbps": 180.0,
                        "rlc_dl_delay_ms": 15.0,
                        "rlc_ul_delay_ms": 20.0,
                        "mac_dl_harq_retx": 2.5,
                        "mac_ul_harq_retx": 3.0,
                        "active_ues": 150,
                        "ue_connect_success_rate": 98.5,
                        "ul_traffic_volume_gb": 10.5,
                        "dl_traffic_volume_gb": 45.2,
                    }
                ],
                "source": "csv",
            }
        }
