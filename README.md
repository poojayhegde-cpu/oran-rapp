# O-RAN Non-RT RIC rApp - Telemetry & Trend Detection

A lightweight O-RAN rApp for the Non-Real-Time RAN Intelligent Controller (RIC) that reads RAN telemetry data and detects trends in key performance indicators.

## Features

- **Multi-Source Ingestion**: Read telemetry from CSV files or Kafka topics
- **Simple Trend Detection**: Linear regression-based trend analysis for all metrics
- **RESTful API**: FastAPI endpoints for telemetry ingestion and trend analysis
- **Production-Ready**: Type hints, structured logging, Docker containerization

## Project Structure

```
oran-rapp/
├── src/
│   ├── ingestion/       # CSV and Kafka data sources
│   ├── models/          # Trend detection models
│   ├── utils/           # Config and logging
│   └── main.py          # FastAPI application
├── data/                # Sample telemetry CSV
├── tests/               # Unit tests
└── docker/              # Docker configuration
```

## Quick Start

### Prerequisites
- Python 3.10+
- Docker (optional)

### Local Installation

```bash
# Clone/navigate to project
cd oran-rapp

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env

# Run the application
python -m src.main
```

The API will be available at `http://localhost:8000`

### Using Docker

```bash
# Build
docker build -f docker/Dockerfile -t oran-rapp:latest .

# Run
docker-compose -f docker/docker-compose.yml up
```

## API Endpoints

### Health Check
```bash
GET /health
```

### Ingest Telemetry
```bash
POST /api/v1/telemetry/ingest
```

### Get All Trends
```bash
GET /api/v1/trends
```

Returns trend analysis (direction, slope, strength, statistics) for all metrics.

### Get Critical Trends
```bash
GET /api/v1/trends/critical
```

Returns only significant trends (high R² value).

## Trend Detection

The app analyzes **12 key RAN metrics**:
- **Physical Layer**: PRB usage, CQI, RSRP, SINR
- **RLC Layer**: DL/UL throughput, DL/UL latency
- **MAC Layer**: DL/UL HARQ retransmissions
- **Connection**: Active UEs, connection success rate

For each metric, the trend detector returns:
- **Trend**: `increasing`, `decreasing`, or `flat`
- **Slope**: Rate of change
- **Strength**: R² value (0-1, higher = more significant)
- **Statistics**: Latest, avg, min, max, std values

## Example Response

```json
{
  "status": "success",
  "metrics_analyzed": 12,
  "trends": {
    "prb_usage": {
      "trend": "increasing",
      "slope": 0.542,
      "strength": 0.87,
      "latest_value": 88.5,
      "avg_value": 75.3,
      "min_value": 60.2,
      "max_value": 90.1,
      "std_value": 8.5
    },
    ...
  }
}
```

## Configuration

Edit `.env` to customize:

```
DEBUG=true
LOG_LEVEL=INFO
KAFKA_ENABLED=false
CSV_DATA_PATH=./data/sample_telemetry.csv
AGENT_ALERT_THRESHOLD=0.85
```

## Testing

```bash
# Run tests
pytest tests/ -v

# Run specific test
pytest tests/test_trend_detection.py -v
```

## Development

```bash
# Format code
black src/ tests/

# Lint
ruff check src/

# Type checking
mypy src/
```

## License

Apache 2.0
