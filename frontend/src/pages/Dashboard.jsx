import { useEffect, useState } from 'react';
import api from '../api/client';

export default function Dashboard() {
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const res = await api.get('/dashboard/metrics');
        setMetrics(res.data);
      } catch (err) {
        console.error(err);
      }
    };
    fetchMetrics();
    const interval = setInterval(fetchMetrics, 5000);
    return () => clearInterval(interval);
  }, []);

  if (!metrics) return <div>Loading...</div>;

  return (
    <div>
      <h1 style={{fontSize: '2rem', marginBottom: '20px'}}>Dashboard Insights</h1>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '20px' }}>
        <div className="card"><h3>Total Users</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold'}}>{metrics.total_users}</p></div>
        <div className="card"><h3>Total Referrals</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold'}}>{metrics.total_referrals}</p></div>
        <div className="card"><h3>Valid Referrals</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold', color: '#16a34a'}}>{metrics.valid_referrals}</p></div>
        <div className="card"><h3>Rejected Referrals</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold', color: '#dc2626'}}>{metrics.rejected_referrals}</p></div>
        <div className="card"><h3>Fraud Attempts</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold', color: '#ea580c'}}>{metrics.fraud_attempts}</p></div>
        <div className="card"><h3>Rewards Distributed</h3><p style={{fontSize: '2.5rem', fontWeight: 'bold', color: '#2563eb'}}>₹{metrics.total_rewards_distributed.toFixed(2)}</p></div>
      </div>
    </div>
  );
}
