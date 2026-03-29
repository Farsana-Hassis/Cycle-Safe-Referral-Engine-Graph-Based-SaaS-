import { useState } from 'react';
import ReactFlow, { Background, Controls } from 'reactflow';
import 'reactflow/dist/style.css';
import api from '../api/client';

export default function GraphView() {
  const [uuid, setUuid] = useState('');
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);

  const buildGraphElements = (node, currentX = 250, currentY = 50, levelWidth = 200, levelNodes = [], levelEdges = []) => {
    levelNodes.push({
      id: node.uuid,
      data: { label: `${node.name} (${node.referral_code})` },
      position: { x: currentX, y: currentY },
      style: { border: '1px solid #111827', padding: 10, borderRadius: 5, background: 'white', minWidth: '150px' }
    });

    if (node.children && node.children.length > 0) {
        let childXOffset = currentX - ((node.children.length - 1) * levelWidth) / 2;
        node.children.forEach(child => {
            levelEdges.push({
                id: `e-${node.uuid}-${child.uuid}`,
                source: node.uuid,
                target: child.uuid,
                type: 'smoothstep'
            });
            buildGraphElements(child, childXOffset, currentY + 100, levelWidth / 1.5, levelNodes, levelEdges);
            childXOffset += levelWidth;
        });
    }
    return { levelNodes, levelEdges };
  };

  const loadGraph = async (e) => {
    e.preventDefault();
    try {
      const res = await api.get(`/user/${uuid}/graph`);
      const { levelNodes, levelEdges } = buildGraphElements(res.data);
      setNodes(levelNodes);
      setEdges(levelEdges);
    } catch (err) {
      alert("Failed to load graph. Invalid UUID or User not found.");
    }
  };

  return (
    <div style={{ height: '700px', display: 'flex', flexDirection: 'column' }}>
      <h1>Referral Graph</h1>
      <form onSubmit={loadGraph} style={{ marginBottom: '20px' }}>
        <input 
          placeholder="Enter User UUID" 
          value={uuid} 
          onChange={e => setUuid(e.target.value)}
          style={{ padding: '10px', width: '300px', marginRight: '10px', border: '1px solid #ccc', borderRadius: '4px' }}
        />
        <button type="submit" style={{ padding: '10px 20px', background: '#111827', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}>Visualize</button>
      </form>
      <div style={{ flex: 1, border: '1px solid #e5e7eb', background: 'white', borderRadius: '8px', overflow: 'hidden' }}>
        {nodes.length > 0 && <ReactFlow nodes={nodes} edges={edges}><Background /><Controls /></ReactFlow>}
      </div>
    </div>
  );
}
