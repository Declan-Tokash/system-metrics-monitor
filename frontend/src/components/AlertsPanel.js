import React from 'react';
import './AlertsPanel.css';

function AlertsPanel({ alerts, anomalies }) {
  const allAlerts = [...alerts];
  
  // Add anomalies as alerts
  if (anomalies && anomalies.length > 0) {
    anomalies.forEach(anomaly => {
      allAlerts.push({
        container_name: anomaly.container_name,
        alerts: [{
          type: 'anomaly',
          severity: anomaly.anomaly_score < -0.5 ? 'high' : 'medium',
          value: anomaly.cpu_usage,
          timestamp: anomaly.timestamp
        }]
      });
    });
  }

  if (allAlerts.length === 0) {
    return (
      <div className="alerts-panel">
        <h3>🚨 Alerts & Anomalies</h3>
        <div className="no-alerts">
          <p>✅ No alerts or anomalies detected</p>
        </div>
      </div>
    );
  }

  return (
    <div className="alerts-panel">
      <h3>🚨 Alerts & Anomalies</h3>
      <div className="alerts-list">
        {allAlerts.map((alertGroup, idx) => (
          <div key={idx} className="alert-group">
            <div className="alert-container-name">
              {alertGroup.container_name}
            </div>
            {alertGroup.alerts && alertGroup.alerts.map((alert, alertIdx) => (
              <div key={alertIdx} className={`alert-item severity-${alert.severity}`}>
                <div className="alert-type">
                  {alert.type === 'cpu_spike' && '🔥 CPU Spike'}
                  {alert.type === 'memory_spike' && '💾 Memory Spike'}
                  {alert.type === 'anomaly' && '⚠️ Anomaly Detected'}
                </div>
                <div className="alert-details">
                  <span>Value: {(alert.value * 100).toFixed(2)}%</span>
                  {alert.threshold && (
                    <span>Threshold: {(alert.threshold * 100).toFixed(2)}%</span>
                  )}
                </div>
                {alert.timestamp && (
                  <div className="alert-timestamp">
                    {new Date(alert.timestamp).toLocaleString()}
                  </div>
                )}
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export default AlertsPanel;

