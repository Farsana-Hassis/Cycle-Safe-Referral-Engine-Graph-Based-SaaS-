import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import GraphView from './pages/GraphView';
import FraudMonitor from './pages/FraudMonitor';
import ActivityFeed from './pages/ActivityFeed';

function App() {
  return (
    <Router>
      <div style={{ display: 'flex' }}>
        <nav style={{ width: '250px', padding: '20px', background: '#111827', color: 'white', minHeight: '100vh' }}>
          <h2>Referral Engine</h2>
          <ul style={{ listStyle: 'none', padding: 0, marginTop: '40px' }}>
            <li style={{ marginBottom: '15px' }}><Link to="/" style={{ color: '#9ca3af', textDecoration: 'none' }}>Dashboard</Link></li>
            <li style={{ marginBottom: '15px' }}><Link to="/graph" style={{ color: '#9ca3af', textDecoration: 'none' }}>Tree Graph</Link></li>
            <li style={{ marginBottom: '15px' }}><Link to="/fraud" style={{ color: '#9ca3af', textDecoration: 'none' }}>Fraud Monitor</Link></li>
            <li style={{ marginBottom: '15px' }}><Link to="/activity" style={{ color: '#9ca3af', textDecoration: 'none' }}>Activity Feed</Link></li>
          </ul>
        </nav>
        <main style={{ flex: 1, padding: '40px' }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/graph" element={<GraphView />} />
            <Route path="/fraud" element={<FraudMonitor />} />
            <Route path="/activity" element={<ActivityFeed />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
