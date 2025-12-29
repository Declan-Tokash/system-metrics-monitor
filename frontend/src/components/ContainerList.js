import React from 'react';
import './ContainerList.css';

function ContainerList({ containers, metrics, selectedContainer, onSelect }) {
  const getContainerMetrics = (containerName) => {
    return metrics.find(m => m.container_name === containerName);
  };

  const getStatusColor = (cpu, memory) => {
    if (cpu > 0.8 || memory > 0.8) return 'status-high';
    if (cpu > 0.5 || memory > 0.5) return 'status-medium';
    return 'status-low';
  };

  return (
    <div className="container-list">
      <h2>Containers</h2>
      <div className="container-items">
        {containers.map((container) => {
          const containerMetrics = getContainerMetrics(container);
          const cpu = containerMetrics?.cpu_usage || 0;
          const memory = containerMetrics?.memory_usage || 0;
          const statusClass = getStatusColor(cpu, memory);
          const isSelected = container === selectedContainer;

          return (
            <div
              key={container}
              className={`container-item ${isSelected ? 'selected' : ''} ${statusClass}`}
              onClick={() => onSelect(container)}
            >
              <div className="container-name">{container}</div>
              {containerMetrics && (
                <div className="container-stats">
                  <span className="stat">CPU: {(cpu * 100).toFixed(1)}%</span>
                  <span className="stat">Mem: {(memory * 100).toFixed(1)}%</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default ContainerList;

