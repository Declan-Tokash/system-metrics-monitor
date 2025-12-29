import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from services.influx_db import fetch_recent_metrics, store_anomaly
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Global model storage for predictions
_prediction_models = {}

def detect_anomalies(df: pd.DataFrame):
    """
    Run Isolation Forest on CPU + Memory metrics.
    Returns a DataFrame with an 'anomaly' column (-1 for anomaly, 1 for normal).
    """
    if df.empty or len(df) < 2:
        df['anomaly'] = 1
        return df

    # Prepare features
    features = df[['cpu_usage', 'memory_usage']].values
    
    # Scale features
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    
    # Detect anomalies
    model = IsolationForest(contamination=0.1, random_state=42, n_estimators=100)
    anomalies = model.fit_predict(features_scaled)
    
    df['anomaly'] = anomalies
    df['anomaly_score'] = model.score_samples(features_scaled)
    
    return df

def predict_usage(df: pd.DataFrame, container_name: str, hours_ahead: int = 1):
    """
    Predict CPU and memory usage for the next N hours using simple linear regression.
    Returns predictions for future timestamps.
    """
    if df.empty or len(df) < 10:
        return None
    
    try:
        from sklearn.linear_model import LinearRegression
        
        # Sort by time
        df = df.sort_values('time')
        
        # Create time-based features
        df['time_numeric'] = pd.to_datetime(df['time']).astype(int) / 10**9
        
        # Prepare data
        X = df[['time_numeric']].values
        y_cpu = df['cpu_usage'].values
        y_mem = df['memory_usage'].values
        
        # Train models
        model_cpu = LinearRegression()
        model_mem = LinearRegression()
        
        model_cpu.fit(X, y_cpu)
        model_mem.fit(X, y_mem)
        
        # Predict future timestamps
        last_time = df['time_numeric'].iloc[-1]
        future_times = []
        predictions = []
        
        for i in range(1, hours_ahead * 4 + 1):  # 4 predictions per hour (15 min intervals)
            future_time = last_time + (i * 900)  # 900 seconds = 15 minutes
            future_times.append(future_time)
            
            pred_cpu = model_cpu.predict([[future_time]])[0]
            pred_mem = model_mem.predict([[future_time]])[0]
            
            # Ensure non-negative predictions
            pred_cpu = max(0, pred_cpu)
            pred_mem = max(0, pred_mem)
            
            predictions.append({
                'timestamp': datetime.fromtimestamp(future_time),
                'predicted_cpu': float(pred_cpu),
                'predicted_memory': float(pred_mem)
            })
        
        return predictions
    except Exception as e:
        print(f"Error in prediction for {container_name}: {e}")
        return None

def get_anomalies_for_container(container_name: str, hours: int = 24):
    """
    Get recent anomalies for a specific container.
    """
    df = fetch_recent_metrics()
    if df.empty:
        return []
    
    # Filter by container and time
    container_df = df[df['container_name'] == container_name].copy()
    if container_df.empty:
        return []
    
    # Detect anomalies
    container_df = detect_anomalies(container_df)
    
    # Filter anomalies only
    anomalies = container_df[container_df['anomaly'] == -1]
    
    # Convert to list of dicts
    result = []
    for _, row in anomalies.iterrows():
        result.append({
            'container_name': row['container_name'],
            'timestamp': str(row['time']),
            'cpu_usage': float(row['cpu_usage']),
            'memory_usage': float(row['memory_usage']),
            'anomaly_score': float(row.get('anomaly_score', 0))
        })
    
    return result

def check_spike_thresholds(cpu_usage: float, memory_usage: float, 
                           cpu_threshold: float = 0.8, memory_threshold: float = 0.8):
    """
    Check if usage exceeds thresholds (simple spike detection).
    Returns dict with alert status.
    """
    alerts = []
    
    if cpu_usage > cpu_threshold:
        alerts.append({
            'type': 'cpu_spike',
            'severity': 'high' if cpu_usage > 0.9 else 'medium',
            'value': cpu_usage,
            'threshold': cpu_threshold
        })
    
    if memory_usage > memory_threshold:
        alerts.append({
            'type': 'memory_spike',
            'severity': 'high' if memory_usage > 0.9 else 'medium',
            'value': memory_usage,
            'threshold': memory_threshold
        })
    
    return alerts