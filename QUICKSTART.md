"""
O-RAN Non-RT RIC rApp - Simplified Telemetry & Trend Detection
================================================================

PROJECT OVERVIEW
================

This is a lightweight O-RAN rApp that:
✓ Reads RAN telemetry data from CSV or Kafka
✓ Detects trends in 12 key performance metrics
✓ Exposes REST API endpoints for analysis
✓ Runs in Docker containers

SIMPLIFIED ARCHITECTURE
=======================

Data Flow:
  CSV/Kafka → Ingestion → Trend Analysis → REST API

Components:
  • Ingestion (CSV + Kafka)      - Read telemetry sources
  • Trend Detector               - Linear regression analysis
  • FastAPI Application          - REST API server

QUICK START
===========

1. Windows (PowerShell):
   .\start.ps1

2. Linux/macOS (Bash):
   bash start.sh

3. Manual:
   python -m venv venv
   source venv/bin/activate  # or: venv\Scripts\activate (Windows)
   pip install -r requirements.txt
   cp .env.example .env
   python -m src.main

4. Docker:
   docker-compose -f docker/docker-compose.yml up

ACCESS API
==========

http://localhost:8000

Endpoints:
  GET  /health                  - Health check
  POST /api/v1/telemetry/ingest - Ingest telemetry
  GET  /api/v1/trends           - Get all trends
  GET  /api/v1/trends/critical  - Get critical trends (high significance)

API DOCS
========

Interactive API documentation:
  http://localhost:8000/docs (Swagger UI)
  http://localhost:8000/redoc (ReDoc)

CONFIGURATION
=============

Environment variables (.env):
  DEBUG=true                        - Debug mode
  LOG_LEVEL=INFO                    - Logging level
  HOST=0.0.0.0                      - Server host
  PORT=8000                         - Server port
  KAFKA_ENABLED=false               - Enable Kafka
  KAFKA_BOOTSTRAP_SERVERS=...       - Kafka brokers
  CSV_DATA_PATH=./data/sample_telemetry.csv - CSV file path
  AGENT_ALERT_THRESHOLD=0.85        - Trend significance threshold

SAMPLE DATA
===========

Located at: ./data/sample_telemetry.csv

Includes 10 minutes of telemetry with:
  - Cell ID: cell001
  - DU ID: du001
  - 14 RAN metrics per record

FORMAT: timestamp, cell_id, du_id, prb_usage, cqi_avg, rsrp_avg, sinr_avg,
        rlc_dl_throughput_mbps, rlc_ul_throughput_mbps, rlc_dl_delay_ms,
        rlc_ul_delay_ms, mac_dl_harq_retx, mac_ul_harq_retx, active_ues,
        ue_connect_success_rate, ul_traffic_volume_gb, dl_traffic_volume_gb

TREND DETECTION
===============

Metrics Analyzed (12 total):
  Physical Layer:
    - prb_usage           (0-100%)
    - cqi_avg             (0-15)
    - rsrp_avg            (-140 to -30 dBm)
    - sinr_avg            (-20 to +40 dB)
  
  RLC Layer:
    - rlc_dl_throughput_mbps    (Mbps)
    - rlc_ul_throughput_mbps    (Mbps)
    - rlc_dl_delay_ms           (ms)
    - rlc_ul_delay_ms           (ms)
  
  MAC Layer:
    - mac_dl_harq_retx    (%)
    - mac_ul_harq_retx    (%)
  
  Connection:
    - active_ues                (count)
    - ue_connect_success_rate   (%)

Trend Output for Each Metric:
  {
    "metric_name": {
      "trend": "increasing" | "decreasing" | "flat",
      "slope": <rate of change>,
      "direction": "increasing" | "decreasing" | "flat",
      "strength": <R² value, 0-1>,
      "r_squared": <R² value>,
      "latest_value": <most recent value>,
      "avg_value": <average>,
      "min_value": <minimum>,
      "max_value": <maximum>,
      "std_value": <standard deviation>
    }
  }

TESTING
=======

Run all tests:
  pytest tests/ -v

Run specific test file:
  pytest tests/test_trend_detection.py -v
  pytest tests/test_ingestion.py -v
  pytest tests/test_integration.py -v

Coverage:
  pytest tests/ --cov=src

DEVELOPMENT
===========

Format code:
  black src/ tests/

Lint:
  ruff check src/

Type checking:
  mypy src/

FILE STRUCTURE
==============

oran-rapp/
├── src/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── schemas.py             # Pydantic models
│   │   ├── csv_source.py          # CSV reader
│   │   ├── kafka_source.py        # Kafka consumer
│   │   └── manager.py             # Unified ingestion
│   ├── models/
│   │   ├── __init__.py
│   │   └── trend_detector.py      # Trend analysis
│   ├── features/
│   │   └── __init__.py            # (kept for future)
│   ├── agents/
│   │   └── __init__.py            # (kept for future)
│   ├── api/
│   │   └── __init__.py            # (kept for future)
│   └── utils/
│       ├── __init__.py
│       ├── config.py              # Settings
│       └── logger.py              # Logging setup
├── data/
│   └── sample_telemetry.csv       # Sample data
├── tests/
│   ├── __init__.py
│   ├── test_ingestion.py
│   ├── test_features.py
│   ├── test_trend_detection.py
│   └── test_integration.py
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── pyproject.toml                 # Project config
├── requirements.txt               # Dependencies
├── .env.example                   # Environment template
├── .gitignore
├── README.md
├── run.py                         # Run script
├── start.sh                       # Linux/macOS start
├── start.ps1                      # Windows start
└── QUICKSTART.md                  # This file

DEPENDENCIES
============

Core:
  - fastapi               REST framework
  - uvicorn              ASGI server
  - pydantic             Data validation
  - pandas               Data manipulation
  - numpy                Numerical computing
  - scikit-learn         ML algorithms (linear regression)

Integration:
  - kafka-python         Kafka consumer
  - python-dotenv        Environment config
  - structlog            Structured logging

Development:
  - pytest               Testing framework
  - black                Code formatter
  - ruff                 Linter
  - mypy                 Type checker

PRODUCTION CONSIDERATIONS
==========================

1. Data Persistence: Add database for telemetry storage
2. Metrics: Add Prometheus endpoint for monitoring
3. Authentication: Add API key or OAuth2
4. Rate Limiting: Implement for API endpoints
5. Caching: Add Redis for performance
6. Alerting: Integrate with alerting systems (Slack, email)
7. Horizontal Scaling: Deploy multiple instances with load balancer

ERROR HANDLING
==============

✓ CSV file not found → Returns None, logs warning
✓ Kafka connection failed → Falls back to CSV
✓ Invalid telemetry data → Skipped with validation error logged
✓ Insufficient data for trend → Returns "insufficient_data"
✓ API errors → HTTP 500 with error details

LOGGING
=======

Structured JSON logging to stdout:
  {
    "timestamp": "2024-01-15T10:30:45.123456Z",
    "level": "INFO",
    "name": "src.main",
    "message": "Ingested 10 telemetry records from csv"
  }

Log levels controlled via LOG_LEVEL environment variable.

LICENSE
=======

Apache 2.0

For questions or contributions, contact the O-RAN team.
"""
