# System Monitoring Dashboard

A comprehensive system monitoring application that tracks container CPU and memory usage, performs ML-based anomaly detection, and provides predictions for over-usage.

## Features

- **Real-time Monitoring**: Track CPU and memory usage for all Docker containers
- **ML-Powered Anomaly Detection**: Uses Isolation Forest algorithm to detect unusual patterns
- **Usage Predictions**: Predicts future CPU and memory usage using linear regression
- **Alert System**: Automatic alerts for CPU and memory spikes
- **Historical Data**: View historical metrics with interactive charts
- **WebSocket Support**: Real-time updates via WebSocket connections
- **Modern Dashboard**: Beautiful React-based frontend with responsive design

## Architecture

- **Backend**: FastAPI (Python) with ML services
- **Frontend**: React with Recharts for visualization
- **Metrics Collection**: Prometheus + cAdvisor
- **Data Storage**: InfluxDB
- **ML Models**: scikit-learn (Isolation Forest, Linear Regression)

## Prerequisites

- Docker and Docker Compose
- Node.js 16+ (for frontend development)
- Python 3.9+ (for backend development)
- InfluxDB token (for cloud InfluxDB or local instance)

## Setup

### 1. Environment Variables

Create a `.env` file in the backend directory:

```env
PROMETHEUS_URL=http://prometheus:9090
INFLUXDB_TOKEN=your_influxdb_token_here
```

### 2. Start Infrastructure Services

```bash
docker-compose up -d cadvisor prometheus nginx stress
```

This starts:
- **cAdvisor**: Container metrics exporter (port 8080)
- **Prometheus**: Metrics database (port 9090)
- **Nginx**: Test container for monitoring
- **Stress**: Test container that generates CPU load

### 3. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Start Backend

```bash
# Development
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Or using Docker
docker-compose up backend
```

The API will be available at `http://localhost:8000`

API Documentation: `http://localhost:8000/docs`

### 5. Frontend Setup

```bash
cd frontend
npm install
npm start
```

The dashboard will be available at `http://localhost:3000`

## API Endpoints

### Metrics
- `GET /metrics/all` - Get all current metrics
- `GET /metrics/cpu` - Get CPU metrics for all containers
- `GET /metrics/memory` - Get memory metrics for all containers
- `GET /metrics/cpu/{container_name}` - Get CPU metrics for specific container
- `GET /metrics/memory/{container_name}` - Get memory metrics for specific container
- `GET /metrics/historical` - Get historical metrics (optional: `?container_name=X&hours=24`)
- `GET /metrics/historical/{container_name}` - Get historical metrics for container

### ML & Alerts
- `GET /anomalies` - Get detected anomalies (optional: `?container_name=X&hours=24`)
- `GET /anomalies/{container_name}` - Get anomalies for specific container
- `GET /predictions/{container_name}` - Get usage predictions (optional: `?hours_ahead=1`)
- `GET /alerts/check` - Check for current alerts (optional: `?container_name=X`)

### Containers
- `GET /containers` - List all running containers
- `GET /health` - Health check endpoint

### WebSocket
- `WS /ws` - Real-time metrics stream

## How It Works

1. **Metrics Collection**: The scheduler collects metrics from Prometheus every minute
2. **Data Storage**: Metrics are stored in InfluxDB for historical analysis
3. **Anomaly Detection**: Isolation Forest algorithm runs every 5 minutes to detect anomalies
4. **Predictions**: Linear regression models predict future usage based on historical trends
5. **Alerts**: Threshold-based alerts trigger when CPU/memory exceeds 80%

## ML Models

### Anomaly Detection (Isolation Forest)
- Detects unusual patterns in CPU and memory usage
- Contamination rate: 10% (configurable)
- Uses standardized features for better accuracy

### Usage Prediction (Linear Regression)
- Predicts CPU and memory usage for next N hours
- Uses time-based features
- Provides 15-minute interval predictions

## Dashboard Features

- **Container List**: View all containers with real-time status indicators
- **Current Metrics**: Display current CPU and memory usage
- **Historical Charts**: Interactive line charts showing usage over time
- **Alerts Panel**: Real-time alerts and anomaly notifications
- **Predictions**: Future usage predictions with visualizations

## Development

### Backend Development

```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload
```

### Frontend Development

```bash
cd frontend
npm start
```

### Running Tests

```bash
# Backend tests (when implemented)
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## Troubleshooting

### Prometheus Connection Issues
- Ensure Prometheus is running: `docker ps | grep prometheus`
- Check Prometheus URL in `.env` file
- Verify network connectivity between services

### InfluxDB Connection Issues
- Verify your InfluxDB token is correct
- Check InfluxDB host URL
- Ensure database "system-metrics" exists

### No Metrics Showing
- Wait a few minutes for metrics to be collected
- Check if containers are running: `docker ps`
- Verify cAdvisor is accessible at `http://localhost:8080`

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

