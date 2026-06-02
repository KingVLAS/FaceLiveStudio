import { useEffect, useState } from 'react'
import { getHealth } from '../api/api'

export default function Home() {
  const [status, setStatus] = useState<'checking' | 'ok' | 'error'>('checking')

  useEffect(() => {
    getHealth().then(() => setStatus('ok')).catch(() => setStatus('error'))
  }, [])

  const color = status === 'ok' ? '#4ade80' : status === 'error' ? '#f87171' : '#facc15'

  return (
    <div style={{ padding: '2rem' }}>
      <h1 style={{ fontSize: '1.75rem', marginBottom: '0.5rem' }}>FaceLive Studio Local</h1>
      <p style={{ color: '#888', marginBottom: '1.5rem' }}>
        Backend:{' '}
        <span style={{ color }}>
          {status === 'checking' ? 'conectando...' : status === 'ok' ? 'conectado ✓' : 'no disponible ✗'}
        </span>
      </p>
      <div style={{ background: '#1a1a1a', borderRadius: '8px', padding: '1.5rem', maxWidth: '480px' }}>
        <h2 style={{ fontSize: '1rem', color: '#aaa', marginBottom: '1rem' }}>Inicio rápido</h2>
        <ol style={{ color: '#ccc', lineHeight: '2', paddingLeft: '1.2rem', margin: 0 }}>
          <li>Coloca <code style={code}>micara.jpg</code> en el Escritorio</li>
          <li>Coloca <code style={code}>inswapper_128.onnx</code> en <code style={code}>local_data/models/</code></li>
          <li>Abre <a href="/golden-test" style={{ color: '#818cf8' }}>Prueba de Oro</a></li>
        </ol>
      </div>
    </div>
  )
}

const code: React.CSSProperties = {
  background: '#2a2a2a',
  padding: '1px 6px',
  borderRadius: '4px',
  fontFamily: 'monospace',
  fontSize: '0.85em',
  color: '#c4b5fd',
}
