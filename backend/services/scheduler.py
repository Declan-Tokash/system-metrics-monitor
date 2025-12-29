# services/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from services.prometheus import get_cpu_metrics, get_memory_metrics
from services.influx_db import store_metrics, fetch_recent_metrics, store_anomaly
from services.ml_service import detect_anomalies, check_spike_thresholds
from datetime import datetime

def collect_and_store_all_metrics():
    """Collect metrics from Prometheus and store in InfluxDB"""
    try:
        print(f"📊 Collecting metrics at {datetime.now().isoformat()}")
        cpu_metrics = get_cpu_metrics()
        mem_metrics = get_memory_metrics()

        if not cpu_metrics and not mem_metrics:
            print("⚠️  No metrics found from Prometheus. Check if containers are running and Prometheus is accessible.")
            return

        cpu_map = {m["container_name"]: m["cpu_per_sec"] for m in cpu_metrics}
        mem_map = {m["container_name"]: m["memory_bytes"] for m in mem_metrics}

        combined_metrics = []
        for container_name in set(cpu_map.keys()) | set(mem_map.keys()):
            cpu_val = cpu_map.get(container_name, 0)
            mem_val = mem_map.get(container_name, 0)
            
            # Normalize memory to percentage (assuming 1GB = 100% for simplicity)
            # In production, you'd get actual container limits
            mem_percent = min(mem_val / (1024**3), 1.0)  # Convert bytes to GB, cap at 100%
            
            combined_metrics.append({
                "container_name": container_name,
                "cpu_usage": cpu_val,
                "memory_usage": mem_percent
            })
            
            # Check for spikes
            alerts = check_spike_thresholds(cpu_val, mem_percent)
            if alerts:
                print(f"🚨 Alert for {container_name}: {alerts}")

        if combined_metrics:
            store_metrics(combined_metrics, measurement="container_metrics")
            print(f"✅ Collected and stored metrics for {len(combined_metrics)} containers")
        else:
            print("⚠️  No metrics to store")
    except Exception as e:
        print(f"❌ Error collecting metrics: {e}")
        import traceback
        traceback.print_exc()

def detect_and_store_anomalies():
    """Detect anomalies using ML and store them"""
    try:
        df = fetch_recent_metrics(hours=1)  # Check last hour
        if df.empty:
            return
        
        # Group by container and detect anomalies
        grouped = df.groupby('container_name')
        for container_name, group in grouped:
            if len(group) < 2:
                continue
            
            # Detect anomalies
            group_with_anomalies = detect_anomalies(group.copy())
            
            # Store anomalies
            anomalies = group_with_anomalies[group_with_anomalies['anomaly'] == -1]
            for _, row in anomalies.iterrows():
                store_anomaly(
                    container_name=row['container_name'],
                    cpu_usage=row['cpu_usage'],
                    memory_usage=row['memory_usage'],
                    anomaly_score=row.get('anomaly_score', 0)
                )
                print(f"🚨 Anomaly detected for {container_name}: CPU={row['cpu_usage']:.2f}, Memory={row['memory_usage']:.2f}")
    except Exception as e:
        print(f"Error detecting anomalies: {e}")

def start_scheduler():
    """Start background scheduler for metric collection and anomaly detection"""
    scheduler = BackgroundScheduler()
    scheduler.add_job(collect_and_store_all_metrics, "interval", minutes=1, id="collect_metrics")
    scheduler.add_job(detect_and_store_anomalies, "interval", minutes=5, id="detect_anomalies")
    scheduler.start()
    print("✅ Scheduler started")
