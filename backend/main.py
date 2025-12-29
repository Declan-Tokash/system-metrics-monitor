from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import services.prometheus as prometheus
from services.scheduler import start_scheduler
from services.influx_db import fetch_recent_metrics, fetch_anomalies
from services.ml_service import detect_anomalies, predict_usage, get_anomalies_for_container, check_spike_thresholds
from typing import Optional
import json
import asyncio
from datetime import datetime, timedelta

app = FastAPI(title="System Metrics API", version="1.0.0")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connections manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.on_event("startup")
def start_background_tasks():
    print("🚀 Starting System Monitoring API...")
    # Run initial collection immediately
    try:
        from services.scheduler import collect_and_store_all_metrics
        print("📊 Running initial metrics collection...")
        collect_and_store_all_metrics()
    except Exception as e:
        print(f"⚠️  Initial metrics collection failed: {e}")
    
    # Start scheduler for periodic collection
    start_scheduler()
    print("✅ API startup complete")

# Real-time metrics endpoints
@app.get("/metrics/cpu")
def cpu_metrics():
    return prometheus.get_cpu_metrics()

@app.get("/metrics/memory")
def memory_metrics():
    return prometheus.get_memory_metrics()

@app.get("/metrics/all")
def all_metrics():
    """Get all current metrics (CPU + Memory) for all containers"""
    cpu_metrics_data = prometheus.get_cpu_metrics()
    mem_metrics_data = prometheus.get_memory_metrics()
    
    cpu_map = {m["container_name"]: m["cpu_per_sec"] for m in cpu_metrics_data}
    mem_map = {m["container_name"]: m["memory_bytes"] for m in mem_metrics_data}
    
    result = []
    for container_name in set(cpu_map.keys()) | set(mem_map.keys()):
        mem_val = mem_map.get(container_name, 0)
        mem_percent = min(mem_val / (1024**3), 1.0)  # Convert to percentage
        
        result.append({
            "container_name": container_name,
            "cpu_usage": cpu_map.get(container_name, 0),
            "memory_usage": mem_percent,
            "memory_bytes": mem_val,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    return result

# Specific container endpoints
@app.get("/metrics/cpu/{container_name}")
def cpu_metrics_container(container_name: str):
    return prometheus.get_cpu_metrics(container_name=container_name)

@app.get("/metrics/memory/{container_name}")
def memory_metrics_container(container_name: str):
    return prometheus.get_memory_metrics(container_name=container_name)

# Historical data endpoints
@app.get("/metrics/historical")
def historical_metrics(container_name: Optional[str] = None, hours: int = 24):
    """Get historical metrics from InfluxDB, with fallback to current metrics"""
    df = fetch_recent_metrics(container_name=container_name, hours=hours)
    
    # If no historical data, fallback to current metrics
    if df.empty:
        # Get current metrics as fallback
        if container_name:
            try:
                cpu_data = prometheus.get_cpu_metrics(container_name=container_name)
                mem_data = prometheus.get_memory_metrics(container_name=container_name)
                if cpu_data and mem_data:
                    cpu_val = cpu_data[0]["cpu_per_sec"]
                    mem_bytes = mem_data[0]["memory_bytes"]
                    mem_percent = min(mem_bytes / (1024**3), 1.0)
                    return [{
                        "container_name": container_name,
                        "cpu_usage": cpu_val,
                        "memory_usage": mem_percent,
                        "timestamp": datetime.utcnow().isoformat()
                    }]
            except:
                pass
        return []
    
    result = []
    for _, row in df.iterrows():
        result.append({
            "container_name": row["container_name"],
            "cpu_usage": float(row["cpu_usage"]),
            "memory_usage": float(row["memory_usage"]),
            "timestamp": str(row["time"])
        })
    
    return result

@app.get("/metrics/historical/{container_name}")
def historical_metrics_container(container_name: str, hours: int = 24):
    """Get historical metrics for a specific container"""
    result = historical_metrics(container_name=container_name, hours=hours)
    if not result:
        # Return helpful message in response
        return {
            "message": f"No historical data available for {container_name}. Metrics collection may still be in progress.",
            "container_name": container_name,
            "suggestion": "Wait a few minutes for the scheduler to collect metrics, or check if InfluxDB is configured."
        }
    return result

# ML and Anomaly Detection endpoints
@app.get("/anomalies")
def get_anomalies(container_name: Optional[str] = None, hours: int = 24):
    """Get detected anomalies"""
    df = fetch_anomalies(container_name=container_name, hours=hours)
    if df.empty:
        return []
    
    result = []
    for _, row in df.iterrows():
        result.append({
            "container_name": row["container_name"],
            "cpu_usage": float(row["cpu_usage"]),
            "memory_usage": float(row["memory_usage"]),
            "anomaly_score": float(row.get("anomaly_score", 0)),
            "timestamp": str(row["time"])
        })
    
    return result

@app.get("/anomalies/{container_name}")
def get_anomalies_container(container_name: str, hours: int = 24):
    """Get anomalies for a specific container"""
    return get_anomalies(container_name=container_name, hours=hours)

@app.get("/predictions/{container_name}")
def get_predictions(container_name: str, hours_ahead: int = 1):
    """Get usage predictions for a container"""
    df = fetch_recent_metrics(container_name=container_name, hours=24)
    
    # If no historical data, try to get current metrics and create a simple prediction
    if df.empty:
        try:
            # Get current metrics as fallback
            cpu_data = prometheus.get_cpu_metrics(container_name=container_name)
            mem_data = prometheus.get_memory_metrics(container_name=container_name)
            
            if cpu_data and mem_data:
                cpu_val = cpu_data[0]["cpu_per_sec"]
                mem_bytes = mem_data[0]["memory_bytes"]
                mem_percent = min(mem_bytes / (1024**3), 1.0)
                
                # Create simple predictions based on current values
                predictions = []
                for i in range(1, hours_ahead * 4 + 1):
                    future_time = datetime.utcnow() + timedelta(minutes=i * 15)
                    predictions.append({
                        "timestamp": future_time.isoformat(),
                        "predicted_cpu": float(cpu_val),
                        "predicted_memory": float(mem_percent)
                    })
                
                return {
                    "container_name": container_name,
                    "predictions": predictions,
                    "note": "Prediction based on current metrics (insufficient historical data)"
                }
        except Exception as e:
            pass
        
        # Return empty predictions instead of 404
        return {
            "container_name": container_name,
            "predictions": [],
            "message": f"Insufficient data for predictions. Wait a few minutes for metrics to be collected."
        }
    
    predictions = predict_usage(df, container_name, hours_ahead)
    if not predictions:
        return {
            "container_name": container_name,
            "predictions": [],
            "message": "Failed to generate predictions. Need at least 10 data points."
        }
    
    return {
        "container_name": container_name,
        "predictions": predictions
    }

@app.get("/alerts/check")
def check_alerts(container_name: Optional[str] = None):
    """Check for current alerts (spikes)"""
    if container_name:
        cpu_data = prometheus.get_cpu_metrics(container_name=container_name)
        mem_data = prometheus.get_memory_metrics(container_name=container_name)
        
        if not cpu_data or not mem_data:
            raise HTTPException(status_code=404, detail=f"Container {container_name} not found")
        
        cpu_usage = cpu_data[0]["cpu_per_sec"]
        mem_bytes = mem_data[0]["memory_bytes"]
        mem_percent = min(mem_bytes / (1024**3), 1.0)
        
        alerts = check_spike_thresholds(cpu_usage, mem_percent)
        return {
            "container_name": container_name,
            "alerts": alerts,
            "current_cpu": cpu_usage,
            "current_memory": mem_percent
        }
    else:
        # Check all containers
        all_metrics_data = all_metrics()
        result = []
        for metric in all_metrics_data:
            alerts = check_spike_thresholds(metric["cpu_usage"], metric["memory_usage"])
            if alerts:
                result.append({
                    "container_name": metric["container_name"],
                    "alerts": alerts,
                    "current_cpu": metric["cpu_usage"],
                    "current_memory": metric["memory_usage"]
                })
        return result

# Container management
@app.get("/containers")
def all_containers():
    """List all running container names"""
    return prometheus.get_all_container_names()

# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Send current metrics every 5 seconds
            metrics = all_metrics()
            await websocket.send_json({
                "type": "metrics",
                "data": metrics,
                "timestamp": datetime.utcnow().isoformat()
            })
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

@app.get("/debug/cache")
def debug_cache():
    """Debug endpoint to check in-memory cache status"""
    from services.influx_db import _metrics_cache
    cache_info = {}
    for container_name, cache in _metrics_cache.items():
        cache_info[container_name] = {
            "count": len(cache),
            "latest": list(cache)[-1] if cache else None
        }
    return {
        "containers_in_cache": list(_metrics_cache.keys()),
        "cache_details": cache_info,
        "total_containers": len(_metrics_cache)
    }

@app.get("/debug/metrics")
def debug_metrics():
    """Debug endpoint to test Prometheus connection"""
    try:
        containers = prometheus.get_all_container_names()
        cpu_metrics = prometheus.get_cpu_metrics()
        mem_metrics = prometheus.get_memory_metrics()
        return {
            "prometheus_connected": True,
            "containers_found": len(containers),
            "container_names": containers,
            "cpu_metrics_count": len(cpu_metrics),
            "memory_metrics_count": len(mem_metrics),
            "sample_cpu": cpu_metrics[:3] if cpu_metrics else [],
            "sample_memory": mem_metrics[:3] if mem_metrics else []
        }
    except Exception as e:
        return {
            "prometheus_connected": False,
            "error": str(e)
        }