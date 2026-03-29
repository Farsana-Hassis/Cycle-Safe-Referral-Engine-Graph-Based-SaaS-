import { useEffect, useState } from 'react';
import api from '../api/client';

export default function FraudMonitor() {
  const [flags, setFlags] = useState([]);

  useEffect(() => {
    api.get('/fraud/flags').then(res => setFlags(res.data)).catch(console.error);
  }, []);

  const getColor = (reason) => {
    if (reason === 'cycle') return '#fee2e2'; // red
    if (reason === 'velocity') return '#fef3c7'; // amber
    return '#f3f4f6'; // gray
  };

  return (
    <div>
      <h1>Fraud Monitor</h1>
      <div style={{ overflowX: 'auto', background: 'white', borderRadius: '8px', border: '1px solid #e5e7eb' }}>
        <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ background: '#f9fafb', borderBottom: '2px solid #e5e7eb' }}>
              <th style={{ padding: '16px' }}>Reason</th>
              <th style={{ padding: '16px' }}>Detail</th>
              <th style={{ padding: '16px' }}>Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {flags.map((flag, idx) => (
              <tr key={idx} style={{ background: getColor(flag.reason), borderBottom: '1px solid #e5e7eb' }}>
                <td style={{ padding: '16px', fontWeight: 'bold', textTransform: 'uppercase' }}>{flag.reason}</td>
                <td style={{ padding: '16px' }}>{flag.detail}</td>
                <td style={{ padding: '16px' }}>{new Date(flag.timestamp).toLocaleString()}</td>
              </tr>
            ))}
            {flags.length === 0 && <tr><td colSpan="3" style={{ padding: '16px', textAlign: 'center' }}>No fraud attempts recorded.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
