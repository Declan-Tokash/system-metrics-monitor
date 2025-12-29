import os
from influxdb_client_3 import InfluxDBClient3, Point
from datetime import datetime, timedelta
import pandas as pd
from collections import deque

token = os.environ.get("INFLUXDB_TOKEN")   # store this securely
org = "Dev Team"
host = os.environ.get("INFLUXDB_HOST", "https://us-east-1-1.aws.cloud2.influxdata.com")
database = os.environ.get("INFLUXDB_DATABASE", "system-metrics")

# In-memory cache as fallback (stores last 1000 data points per container)
_metrics_cache = {}  # {container_name: deque of metrics}

# Initialize client only if token is provided
client = None
if token and token != "your_influxdb_token_here":
    try:
        client = InfluxDBClient3(host=host, token=token, org=org)
        # Test connection with a simple query
        try:
            test_query = 'SELECT 1'
            client.query(query=test_query, database=database, language="sql")
            print(f"✅ InfluxDB client initialized and connected for database: {database}")
        except Exception as test_error:
            print(f"⚠️  Warning: InfluxDB client initialized but connection test failed: {test_error}")
            print("   Will use in-memory cache. Check your INFLUXDB_TOKEN and network connection.")
            client = None  # Disable client if connection fails
    except Exception as e:
        print(f"⚠️  Warning: Could not initialize InfluxDB client: {e}")
        print("   Historical data will not be available. Set INFLUXDB_TOKEN to enable.")
        print("   Using in-memory cache as fallback.")
        client = None
else:
    if not token:
        print("⚠️  Warning: INFLUXDB_TOKEN not set. Historical data will not be available.")
    else:
        print("⚠️  Warning: INFLUXDB_TOKEN appears to be a placeholder. Please set a valid token.")
    print("   Using in-memory cache as fallback.")

def store_metrics(metrics: list, measurement: str):
    # Always store in memory cache
    now = datetime.utcnow()
    for m in metrics:
        container_name = m["container_name"]
        if container_name not in _metrics_cache:
            _metrics_cache[container_name] = deque(maxlen=1000)  # Keep last 1000 points
        
        _metrics_cache[container_name].append({
            "container_name": container_name,
            "cpu_usage": float(m["cpu_usage"]),
            "memory_usage": float(m["memory_usage"]),
            "time": now
        })
    
    # Also store in InfluxDB if configured
    if not client:
        return  # Skip if InfluxDB not configured
    
    try:
        points = []
        for m in metrics:
            point = (
                Point(measurement)
                .tag("container_name", m["container_name"])
                .field("cpu_usage", float(m["cpu_usage"]))
                .field("memory_usage", float(m["memory_usage"]))
                .time(now)
            )
            points.append(point)
        
        if points:
            client.write(database=database, record=points)
            print(f"✅ Stored {len(points)} metrics to InfluxDB")
    except Exception as e:
        print(f"❌ Error storing metrics to InfluxDB: {e}")
    
    # Always print cache status for debugging
    if metrics:
        print(f"💾 Cache now contains data for {len(_metrics_cache)} containers")
        for m in metrics:
            cont_name = m["container_name"]
            if cont_name in _metrics_cache:
                print(f"   - {cont_name}: {len(_metrics_cache[cont_name])} data points")

def store_anomaly(container_name: str, cpu_usage: float, memory_usage: float, anomaly_score: float):
    """Store detected anomaly in InfluxDB"""
    if not client:
        return  # Skip if InfluxDB not configured
    try:
        point = (
            Point("container_anomalies")
            .tag("container_name", container_name)
            .field("cpu_usage", float(cpu_usage))
            .field("memory_usage", float(memory_usage))
            .field("anomaly_score", float(anomaly_score))
            .time(datetime.utcnow())
        )
        client.write(database=database, record=point)
    except Exception as e:
        print(f"❌ Error storing anomaly: {e}")

# def write_anomalies(df: pd.DataFrame):
#     """
#     Write anomalies back to InfluxDB (for visualization or alerting).
#     """
#     anomalies = df[df["anomaly"] == -1]
#     if anomalies.empty:
#         print("✅ No anomalies detected.")
#         return

#     write_api = client.write_api()
#     points = []

#     for _, row in anomalies.iterrows():
#         point = (
#             Point("container_anomalies")
#             .tag("container", row["container"])
#             .field("cpu_usage", float(row["cpu_usage"]))
#             .field("memory_usage", float(row["memory_usage"]))
#             .field("anomaly", 1)
#             .time(row["time"])
#         )
#         points.append(point)

#     write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=points)
#     print(f"🚨 {len(points)} anomalies written to InfluxDB!")

def fetch_recent_metrics(container_name: str = None, hours: int = 24):
    """
    Query InfluxDB for recent container metrics (CPU + Memory).
    Falls back to in-memory cache if InfluxDB is not available.
    """
    # Try InfluxDB first if available
    if client:
        try:
            # Calculate time threshold
            time_threshold = (datetime.utcnow() - timedelta(hours=hours)).isoformat() + "Z"
            
            if container_name:
                # Escape single quotes in container name
                container_name_escaped = container_name.replace("'", "''")
                query = f'''
                SELECT * FROM "container_metrics"
                WHERE container_name = '{container_name_escaped}'
                AND time >= '{time_threshold}'
                ORDER BY time DESC
                '''
            else:
                query = f'''
                SELECT * FROM "container_metrics"
                WHERE time >= '{time_threshold}'
                ORDER BY time DESC
                '''
            
            # InfluxDB 3.0 uses SQL, not InfluxQL
            try:
                # Note: timeout parameter may not be available in all versions
                # If it fails, we'll catch and fall back to cache
                table = client.query(query=query, database=database, language="sql")
            except Exception as query_error:
                # If query fails, fall back to cache
                error_str = str(query_error)
                if "timeout" in error_str.lower() or "IOError" in error_str or "never sent" in error_str:
                    print(f"⚠️  InfluxDB connection timeout/error. Using cache instead.")
                else:
                    print(f"⚠️  InfluxDB query failed: {error_str[:100]}")
                raise query_error
            
            if table is not None and len(table) > 0:
                df = table.to_pandas()
                if not df.empty:
                    # Rename time column if it exists
                    if "time" in df.columns:
                        df["time"] = pd.to_datetime(df["time"])
                    elif "_time" in df.columns:
                        df.rename(columns={"_time": "time"}, inplace=True)
                        df["time"] = pd.to_datetime(df["time"])
                    return df
        except Exception as e:
            error_msg = str(e)
            # Don't print full stack trace for connection errors, just the message
            if "IOError" in error_msg or "timeout" in error_msg.lower() or "connection" in error_msg.lower():
                print(f"⚠️  InfluxDB connection issue: {error_msg[:100]}")
                print("   Falling back to in-memory cache...")
            else:
                print(f"❌ Error fetching metrics from InfluxDB: {e}")
            # Fall through to cache
    
    # Fallback to in-memory cache
    time_threshold = datetime.utcnow() - timedelta(hours=hours)
    all_data = []
    
    if container_name:
        containers_to_check = [container_name]
    else:
        containers_to_check = list(_metrics_cache.keys())
    
    for cont_name in containers_to_check:
        if cont_name in _metrics_cache:
            for metric in _metrics_cache[cont_name]:
                if metric["time"] >= time_threshold:
                    all_data.append(metric)
    
    if all_data:
        df = pd.DataFrame(all_data)
        df = df.sort_values('time', ascending=False)
        return df
    
    return pd.DataFrame()

def fetch_anomalies(container_name: str = None, hours: int = 24):
    """
    Query InfluxDB for recent anomalies.
    Uses SQL syntax for InfluxDB 3.0.
    """
    if not client:
        return pd.DataFrame()
    
    try:
        # Calculate time threshold
        time_threshold = (datetime.utcnow() - timedelta(hours=hours)).isoformat() + "Z"
        
        if container_name:
            container_name_escaped = container_name.replace("'", "''")
            query = f'''
            SELECT * FROM "container_anomalies"
            WHERE container_name = '{container_name_escaped}'
            AND time >= '{time_threshold}'
            ORDER BY time DESC
            '''
        else:
            query = f'''
            SELECT * FROM "container_anomalies"
            WHERE time >= '{time_threshold}'
            ORDER BY time DESC
            '''
        
        table = client.query(query=query, database=database, language="sql")
        
        if table is None or len(table) < 1:
            return pd.DataFrame()
        
        df = table.to_pandas()
        if df.empty:
            return pd.DataFrame()
        
        # Rename time column if it exists
        if "time" in df.columns:
            df["time"] = pd.to_datetime(df["time"])
        elif "_time" in df.columns:
            df.rename(columns={"_time": "time"}, inplace=True)
            df["time"] = pd.to_datetime(df["time"])
        
        return df
    except Exception as e:
        print(f"❌ Error fetching anomalies from InfluxDB: {e}")
        return pd.DataFrame()

