import React from 'react';
import './Header.css';

function Header({ wsConnected }) {
  return (
    <header className="header">
      <div className="header-content">
        <h1>🚀 System Monitoring Dashboard</h1>
        <div className="header-status">
          <span className={`status-indicator ${wsConnected ? 'connected' : 'disconnected'}`}>
            {wsConnected ? '🟢 Live' : '🔴 Offline'}
          </span>
        </div>
      </div>
    </header>
  );
}

export default Header;

