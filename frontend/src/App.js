import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';
import ContainerList from './components/ContainerList';
import MetricsChart from './components/MetricsChart';
import AlertsPanel from './components/AlertsPanel';
import PredictionsPanel from './components/PredictionsPanel';
import Header from './components/Header';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [containers, setContainers] = useState([]);
  const [selectedContainer, setSelectedContainer] = useState(null);
  const [metrics, setMetrics] = useState([]);
  const [historicalData, setHistoricalData] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [predictions, setPredictions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [wsConnected, setWsConnected] = useState(false);

  useEffect(() => {
    fetchContainers();
    fetchMetrics();
    fetchAnomalies();
    fetchAlerts();
    setupWebSocket();
    
    const interval = setInterval(() => {
      fetchMetrics();
      fetchAnomalies();
      fetchAlerts();
      if (selectedContainer) {
        fetchHistoricalData(selectedContainer);
        fetchPredictions(selectedContainer);
      }
    }, 10000); // Update every 10 seconds

    return () => clearInterval(interval);
  }, [selectedContainer]);

  const setupWebSocket = () => {
    const wsUrl = API_BASE_URL.replace('http://', 'ws://').replace('https://', 'wss://');
    const ws = new WebSocket(`${wsUrl}/ws`);
    
    ws.onopen = () => {
      setWsConnected(true);
      console.log('WebSocket connected');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'metrics') {
        setMetrics(data.data);
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setWsConnected(false);
    };
    
    ws.onclose = () => {
      setWsConnected(false);
      console.log('WebSocket disconnected');
      // Reconnect after 5 seconds
      setTimeout(setupWebSocket, 5000);
    };
  };

  const fetchContainers = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/containers`);
      setContainers(response.data);
      if (response.data.length > 0 && !selectedContainer) {
        setSelectedContainer(response.data[0]);
      }
      setLoading(false);
    } catch (error) {
      console.error('Error fetching containers:', error);
      setLoading(false);
    }
  };

  const fetchMetrics = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/metrics/all`);
      setMetrics(response.data);
    } catch (error) {
      console.error('Error fetching metrics:', error);
    }
  };

  const fetchHistoricalData = async (containerName) => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/metrics/historical/${containerName}?hours=24`
      );
      setHistoricalData(response.data);
    } catch (error) {
      console.error('Error fetching historical data:', error);
    }
  };

  const fetchAnomalies = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/anomalies?hours=24`);
      setAnomalies(response.data);
    } catch (error) {
      console.error('Error fetching anomalies:', error);
    }
  };

  const fetchAlerts = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/alerts/check`);
      setAlerts(Array.isArray(response.data) ? response.data : [response.data]);
    } catch (error) {
      console.error('Error fetching alerts:', error);
    }
  };

  const fetchPredictions = async (containerName) => {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/predictions/${containerName}?hours_ahead=1`
      );
      setPredictions(response.data);
    } catch (error) {
      console.error('Error fetching predictions:', error);
    }
  };

  const handleContainerSelect = (containerName) => {
    setSelectedContainer(containerName);
    fetchHistoricalData(containerName);
    fetchPredictions(containerName);
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <p>Loading system metrics...</p>
      </div>
    );
  }

  const selectedMetrics = metrics.find(m => m.container_name === selectedContainer);

  return (
    <div className="App">
      <Header wsConnected={wsConnected} />
      
      <div className="dashboard-container">
        <div className="sidebar">
          <ContainerList
            containers={containers}
            metrics={metrics}
            selectedContainer={selectedContainer}
            onSelect={handleContainerSelect}
          />
        </div>

        <div className="main-content">
          <div className="metrics-grid">
            <div className="metric-card">
              <h3>Current Metrics</h3>
              {selectedMetrics ? (
                <div className="metric-values">
                  <div className="metric-item">
                    <span className="metric-label">CPU Usage:</span>
                    <span className="metric-value cpu">
                      {(selectedMetrics.cpu_usage * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Memory Usage:</span>
                    <span className="metric-value memory">
                      {(selectedMetrics.memory_usage * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Memory (Bytes):</span>
                    <span className="metric-value">
                      {(selectedMetrics.memory_bytes / 1024 / 1024).toFixed(2)} MB
                    </span>
                  </div>
                </div>
              ) : (
                <p>No metrics available</p>
              )}
            </div>

            <MetricsChart
              containerName={selectedContainer}
              historicalData={historicalData}
            />

            <AlertsPanel alerts={alerts} anomalies={anomalies} />

            <PredictionsPanel predictions={predictions} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;

