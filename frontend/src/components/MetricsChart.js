import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './MetricsChart.css';

function MetricsChart({ containerName, historicalData }) {
  if (!historicalData || historicalData.length === 0) {
    return (
      <div className="chart-card">
        <h3>Historical Metrics</h3>
        <p className="no-data">No historical data available for {containerName}</p>
      </div>
    );
  }

  // Prepare data for chart (last 50 points for performance)
  const chartData = historicalData
    .slice(-50)
    .map(item => ({
      time: new Date(item.timestamp).toLocaleTimeString(),
      cpu: (item.cpu_usage * 100).toFixed(2),
      memory: (item.memory_usage * 100).toFixed(2),
    }));

  return (
    <div className="chart-card">
      <h3>Historical Metrics - {containerName}</h3>
      <ResponsiveContainer width="100%" height={300}>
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
            name="CPU %"
            dot={false}
          />
          <Line 
            type="monotone" 
            dataKey="memory" 
            stroke="#3498db" 
            strokeWidth={2}
            name="Memory %"
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default MetricsChart;

