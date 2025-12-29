import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './PredictionsPanel.css';

function PredictionsPanel({ predictions }) {
  if (!predictions || !predictions.predictions || predictions.predictions.length === 0) {
    return (
      <div className="predictions-panel">
        <h3>🔮 Usage Predictions</h3>
        <p className="no-data">
          {predictions?.message || predictions?.note || "No predictions available. Wait a few minutes for metrics to be collected."}
        </p>
      </div>
    );
  }

  const chartData = predictions.predictions.map(pred => ({
    time: new Date(pred.timestamp).toLocaleTimeString(),
    cpu: (pred.predicted_cpu * 100).toFixed(2),
    memory: (pred.predicted_memory * 100).toFixed(2),
  }));

  const avgCpu = predictions.predictions.reduce((sum, p) => sum + p.predicted_cpu, 0) / predictions.predictions.length;
  const avgMemory = predictions.predictions.reduce((sum, p) => sum + p.predicted_memory, 0) / predictions.predictions.length;

  return (
    <div className="predictions-panel">
      <h3>🔮 Usage Predictions - {predictions.container_name}</h3>
      <div className="prediction-summary">
        <div className="summary-item">
          <span className="summary-label">Avg Predicted CPU:</span>
          <span className={`summary-value ${avgCpu > 0.8 ? 'high' : avgCpu > 0.5 ? 'medium' : 'low'}`}>
            {(avgCpu * 100).toFixed(2)}%
          </span>
        </div>
        <div className="summary-item">
          <span className="summary-label">Avg Predicted Memory:</span>
          <span className={`summary-value ${avgMemory > 0.8 ? 'high' : avgMemory > 0.5 ? 'medium' : 'low'}`}>
            {(avgMemory * 100).toFixed(2)}%
          </span>
        </div>
      </div>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="time" />
          <YAxis label={{ value: 'Usage (%)', angle: -90, position: 'insideLeft' }} />
          <Tooltip />
          <Legend />
          <Line 
            type="monotone" 
            dataKey="cpu" 
            stroke="#e74c3c" 
            strokeWidth={2}
            strokeDasharray="5 5"
            name="Predicted CPU %"
            dot={false}
          />
          <Line 
            type="monotone" 
            dataKey="memory" 
            stroke="#3498db" 
            strokeWidth={2}
            strokeDasharray="5 5"
            name="Predicted Memory %"
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default PredictionsPanel;

