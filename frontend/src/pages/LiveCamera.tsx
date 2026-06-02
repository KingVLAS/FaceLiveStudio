import { useCallback, useEffect, useRef, useState } from 'react'

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface LiveStatus {
  running: boolean
  swap_active: boolean
  virtual_cam_active: boolean
  fps: number
  swap_fps: number
  active_provider: string
  faces_detected: number
  source_loaded: boolean
  source_path: string | null
  model_exists: boolean
  insightface_available: boolean
  error: string | null
  cam_index: number
  resolution: string
}

export default function LiveCamera() {
  const [status, setStatus] = useState<LiveStatus | null>(null)
  const [loading, setLoading] = useState(false)
  const [sourceFile, setSourceFile] = useState<File | null>(null)
  const [sourcePreview, setSourcePreview] = useState<string | null>(null)
  const [camIndex, setCamIndex] = useState(1)  // 0=HP integrada, 1=Lenovo FHDWC300 (confirmado), 2+=Redragon
  const [error, setError] = useState<string | null>(null)
  const [useDefault, setUseDefault] = useState(true)
  const sourceInputRef = useRef<HTMLInputElement>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetchStatus = useCallback(async () => {
    try {
      const r = await fetch(`${BASE}/live-swap/status`)
      const d = await r.json()
      setStatus(d)
    } catch { /* ignore */ }
  }, [])

  useEffect(() => {
    fetchStatus()
    pollRef.current = setInterval(fetchStatus, 1000)
    return () => { if (pollRef.current) clearInterval(pollRef.current) }
  }, [fetchStatus])

  async function handleStart() {
    setError(null)
    setLoading(true)
    try {
      // Cargar source si el usuario eligió una imagen personalizada
      if (!useDefault && sourceFile) {
        const fd = new FormData()
        fd.append('source_image', sourceFile)
        const r = await fetch(`${BASE}/live-swap/source`, { method: 'POST', body: fd })
        const d = await r.json()
        if (!r.ok) throw new Error(d.detail || 'Error cargando imagen source')
      } else if (useDefault) {
        // Intentar cargar micara — si falla, el backend igual intenta auto-cargarla al /start
        const r = await fetch(`${BASE}/live-swap/source/default`, { method: 'POST' })
        if (!r.ok) {
          // No bloquear el inicio si micara no existe; el backend lo manejará
          const d = await r.json()
          setError(`Micara no encontrada en el Escritorio: ${d.detail}. Sube una imagen manualmente.`)
        }
      }

      // Iniciar cámara — el backend auto-carga micara si no hay source
      const r = await fetch(`${BASE}/live-swap/start?cam_index=${camIndex}`, { method: 'POST' })
      const d = await r.json()
      if (!r.ok) throw new Error(d.detail || 'Error iniciando cámara')
      await fetchStatus()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }

  async function handleStop() {
    setLoading(true)
    try {
      await fetch(`${BASE}/live-swap/stop`, { method: 'POST' })
      await fetchStatus()
    } finally {
      setLoading(false)
    }
  }

  function handleSourceChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null
    setSourceFile(f)
    setSourcePreview(f ? URL.createObjectURL(f) : null)
    if (f) setUseDefault(false)
  }

  const running = status?.running ?? false
  const streamUrl = `${BASE}/live-swap/stream`

  return (
    <div style={{ padding: '2rem', maxWidth: '1100px' }}>
      <h1 style={{ fontSize: '1.5rem', marginBottom: '0.25rem' }}>Cámara Virtual en Vivo</h1>
      <p style={{ color: '#888', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
        Face swap en tiempo real · WebCam → InsightFace → Capturadora Hardware (Redragon VC321)
      </p>

      {/* System checks */}
      <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
        <Badge ok={status?.insightface_available}>InsightFace</Badge>
        <Badge ok={status?.model_exists}>inswapper_128.onnx</Badge>
        <Badge ok={status?.virtual_cam_active}>Capturadora Hardware</Badge>
        <Badge ok={running}>Cámara activa</Badge>
        {running && <Badge ok={status?.swap_active}>Face swap ON</Badge>}
        {running && status?.active_provider && (
          <ProviderBadge provider={status.active_provider} />
        )}
      </div>

      {/* GPU warning — solo si está en CPU */}
      {running && status?.active_provider === 'CPU' && (
        <div style={{ ...warnBox, borderColor: '#f59e0b', color: '#fcd34d', background: '#2a1f00', marginBottom: '1rem' }}>
          <b>Sin GPU</b> — corriendo en CPU. El rendimiento será muy bajo.
          Verifica que onnxruntime-gpu[cuda,cudnn] esté instalado.
        </div>
      )}

      {/* Missing model warning */}
      {status && !status.model_exists && (
        <div style={warnBox}>
          <b>Falta el modelo:</b> Coloca <code style={codeStyle}>inswapper_128.onnx</code> en{' '}
          <code style={codeStyle}>local_data/models/inswapper_128.onnx</code>
        </div>
      )}

      {/* Hardware capture window not active info */}
      {status && running && !status.virtual_cam_active && (
        <div style={{ ...warnBox, borderColor: '#60a5fa', color: '#93c5fd' }}>
          Ventana de capturadora no activa — verifica que la Redragon VC321 esté conectada por HDMI y USB, y que Windows la detecte como segunda pantalla en X=1920.
        </div>
      )}

      {/* Main layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '340px 1fr', gap: '1.5rem', alignItems: 'start' }}>

        {/* Controls panel */}
        <div style={panel}>
          {/* Source face */}
          <section style={{ marginBottom: '1.5rem' }}>
            <Label>Cara source (tu cara)</Label>

            {/* Indicador de source activa */}
            {status?.source_loaded ? (
              <div style={{ fontSize: '0.78rem', color: '#4ade80', background: '#0f1f0f', border: '1px solid #166534', borderRadius: '6px', padding: '0.4rem 0.6rem', marginBottom: '0.5rem', marginTop: '0.4rem' }}>
                ✓ Source cargada{status.source_path ? ` — ${status.source_path.split(/[\\/]/).pop()}` : ''}
              </div>
            ) : (
              <div style={{ fontSize: '0.78rem', color: '#f59e0b', background: '#1f1500', border: '1px solid #92400e', borderRadius: '6px', padding: '0.4rem 0.6rem', marginBottom: '0.5rem', marginTop: '0.4rem' }}>
                ○ Sin source — se cargará micara al iniciar, o sube una imagen
              </div>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '0.5rem' }}>
              <label style={radioRow}>
                <input type="radio" checked={useDefault} onChange={() => setUseDefault(true)} />
                <span>Usar <b>micara</b> del Escritorio</span>
              </label>
              <label style={radioRow}>
                <input type="radio" checked={!useDefault} onChange={() => setUseDefault(false)} />
                <span>Subir otra imagen</span>
              </label>
            </div>

            {!useDefault && (
              <div style={{ marginTop: '0.75rem' }}>
                {sourcePreview
                  ? <img src={sourcePreview} alt="source" style={thumbStyle} />
                  : <div style={dropZone}>Selecciona imagen</div>
                }
                <button style={{ ...btnSm, marginTop: '0.5rem' }} onClick={() => sourceInputRef.current?.click()}>
                  {sourceFile ? 'Cambiar' : 'Seleccionar imagen source'}
                </button>
                <input ref={sourceInputRef} type="file" accept=".jpg,.jpeg,.png,.webp" hidden onChange={handleSourceChange} />
              </div>
            )}
          </section>

          {/* Camera index */}
          <section style={{ marginBottom: '1.5rem' }}>
            <Label>Índice de cámara</Label>
            <select
              value={camIndex}
              onChange={e => setCamIndex(Number(e.target.value))}
              disabled={running}
              style={selectStyle}
            >
              {[0,1,2,3].map(i => <option key={i} value={i}>Cámara {i}</option>)}
            </select>
            <p style={{ color: '#555', fontSize: '0.75rem', margin: '0.3rem 0 0' }}>
              0 = HP integrada · 1 = Lenovo · <b>2 = Lenovo (Redragon conectada)</b> · 3 = Redragon
            </p>
          </section>

          {/* Start / Stop */}
          {!running ? (
            <button
              style={{ ...btnPrimary, opacity: loading ? 0.5 : 1 }}
              onClick={handleStart}
              disabled={loading}
            >
              {loading ? 'Iniciando...' : '▶  Iniciar cámara'}
            </button>
          ) : (
            <button style={btnDanger} onClick={handleStop} disabled={loading}>
              ■  Detener cámara
            </button>
          )}

          {/* Stats */}
          {running && status && (
            <div style={{ marginTop: '1rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <Stat label="Display FPS" value={status.fps} />
              <Stat label="Swap FPS" value={status.swap_fps ?? '—'} />
              <Stat label="Caras" value={status.faces_detected} />
              <Stat label="Resolución" value={status.resolution} />
            </div>
          )}

          {/* Error */}
          {error && <div style={{ ...warnBox, marginTop: '1rem' }}>{error}</div>}
          {status?.error && <div style={{ ...warnBox, marginTop: '0.5rem' }}>{status.error}</div>}

          {/* OBS / apps tip */}
          {running && (
            <div style={{ marginTop: '1rem', background: '#111827', border: '1px solid #374151', borderRadius: '8px', padding: '0.75rem', fontSize: '0.78rem', color: '#9ca3af' }}>
              <div style={{ color: '#e5e7eb', fontWeight: 600, marginBottom: '0.5rem' }}>Usar en otras apps</div>

              <div style={{ marginBottom: '0.5rem' }}>
                <span style={{ color: '#a78bfa' }}>Flujo de hardware activo</span><br />
                <span style={{ fontSize: '0.72rem', color: '#6b7280' }}>
                  HDMI OUT notebook → HDMI IN Redragon VC321 → USB → notebook
                </span><br />
                <span style={{ fontSize: '0.72rem', color: '#6b7280' }}>
                  La ventana OpenCV renderiza en pantalla X=1920 (monitor de la capturadora)
                </span>
              </div>

              <div>
                <span style={{ color: '#60a5fa' }}>Zoom / Meet / Sistema biométrico</span><br />
                {status?.virtual_cam_active
                  ? <span style={{ color: '#4ade80' }}>Selecciona <b>"Redragon VC321"</b> (o nombre similar) como cámara</span>
                  : <span style={{ color: '#f59e0b' }}>Ventana de capturadora no inicializada</span>
                }
              </div>
            </div>
          )}
        </div>

        {/* Stream preview */}
        <div style={panel}>
          <Label>Preview en vivo</Label>
          {running ? (
            <div style={{ marginTop: '0.75rem' }}>
              <img
                src={streamUrl}
                alt="live preview"
                style={{ width: '100%', borderRadius: '8px', border: '1px solid #2a2a2a', display: 'block' }}
              />
              {!status?.swap_active && (
                <p style={{ color: '#facc15', fontSize: '0.8rem', marginTop: '0.5rem', textAlign: 'center' }}>
                  ⚠ Face swap no activo — cargando modelo o sin cara detectada
                </p>
              )}
            </div>
          ) : (
            <div style={{ ...dropZone, height: '340px', marginTop: '0.75rem', flexDirection: 'column', gap: '0.5rem' }}>
              <span style={{ fontSize: '2rem' }}>📷</span>
              <span>Presiona "Iniciar cámara"</span>
            </div>
          )}
        </div>
      </div>

      {/* Instructions */}
      <div style={{ marginTop: '2rem', background: '#111', border: '1px solid #1f1f1f', borderRadius: '10px', padding: '1.25rem' }}>
        <h3 style={{ fontSize: '0.95rem', color: '#aaa', marginBottom: '0.75rem' }}>Cómo funciona</h3>
        <ol style={{ color: '#888', lineHeight: '1.9', paddingLeft: '1.2rem', margin: 0, fontSize: '0.875rem' }}>
          <li>La app abre tu webcam</li>
          <li>InsightFace detecta tu cara en cada frame</li>
          <li>El modelo <code style={codeStyle}>inswapper_128.onnx</code> reemplaza tu cara por la imagen source elegida</li>
          <li>El resultado se muestra aquí en el navegador (MJPEG stream)</li>
          <li>El frame procesado se renderiza en pantalla completa en la pantalla de la Redragon VC321 (X=1920). La capturadora lee esa señal HDMI y la expone como cámara USB física en Zoom/Meet</li>
        </ol>
      </div>
    </div>
  )
}

// ── Sub-components ────────────────────────────────────────────────────────────
function ProviderBadge({ provider }: { provider: string }) {
  const colors: Record<string, { border: string; color: string }> = {
    TensorRT: { border: '#4ade80', color: '#86efac' },
    CUDA:     { border: '#22d3ee', color: '#67e8f9' },
    DirectML: { border: '#a78bfa', color: '#c4b5fd' },
    CPU:      { border: '#f87171', color: '#fca5a5' },
  }
  const c = colors[provider] ?? colors.CPU
  return (
    <span style={{ fontSize: '0.75rem', padding: '0.2rem 0.6rem', borderRadius: '20px', border: `1px solid ${c.border}`, color: c.color, fontWeight: 600 }}>
      ⚡ {provider}
    </span>
  )
}

function Badge({ ok, children }: { ok?: boolean; children: React.ReactNode }) {
  const color = ok ? '#4ade80' : '#555'
  return (
    <span style={{ fontSize: '0.75rem', padding: '0.2rem 0.6rem', borderRadius: '20px', border: `1px solid ${color}`, color }}>
      {ok ? '✓' : '○'} {children}
    </span>
  )
}

function Label({ children }: { children: React.ReactNode }) {
  return <div style={{ fontSize: '0.8rem', color: '#666', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '0.25rem' }}>{children}</div>
}

function Stat({ label, value, span }: { label: string; value: string | number; span?: boolean }) {
  return (
    <div style={{ background: '#1a1a1a', borderRadius: '6px', padding: '0.5rem 0.75rem', gridColumn: span ? '1 / -1' : undefined }}>
      <div style={{ fontSize: '0.7rem', color: '#555' }}>{label}</div>
      <div style={{ fontWeight: 600, color: '#c4b5fd', fontSize: '0.95rem' }}>{value}</div>
    </div>
  )
}

// ── Styles ────────────────────────────────────────────────────────────────────
const panel: React.CSSProperties = {
  background: '#141414',
  border: '1px solid #2a2a2a',
  borderRadius: '10px',
  padding: '1.25rem',
}

const warnBox: React.CSSProperties = {
  background: '#2a1515',
  border: '1px solid #f87171',
  borderRadius: '8px',
  padding: '0.75rem 1rem',
  color: '#fca5a5',
  fontSize: '0.875rem',
  marginBottom: '1rem',
}

const btnPrimary: React.CSSProperties = {
  width: '100%',
  background: 'linear-gradient(135deg, #16a34a, #15803d)',
  color: '#fff',
  border: 'none',
  borderRadius: '8px',
  padding: '0.75rem',
  fontSize: '1rem',
  fontWeight: 600,
  cursor: 'pointer',
}

const btnDanger: React.CSSProperties = {
  width: '100%',
  background: '#7f1d1d',
  color: '#fca5a5',
  border: '1px solid #f87171',
  borderRadius: '8px',
  padding: '0.75rem',
  fontSize: '1rem',
  fontWeight: 600,
  cursor: 'pointer',
}

const btnSm: React.CSSProperties = {
  background: '#1f1f1f',
  color: '#c4b5fd',
  border: '1px solid #3f3f5f',
  borderRadius: '6px',
  padding: '0.4rem 0.75rem',
  fontSize: '0.8rem',
  cursor: 'pointer',
}

const selectStyle: React.CSSProperties = {
  background: '#1a1a1a',
  color: '#e4e4e7',
  border: '1px solid #2a2a2a',
  borderRadius: '6px',
  padding: '0.4rem 0.5rem',
  width: '100%',
  marginTop: '0.4rem',
}

const thumbStyle: React.CSSProperties = {
  width: '100%',
  height: '120px',
  objectFit: 'cover',
  borderRadius: '6px',
  border: '1px solid #2a2a2a',
}

const dropZone: React.CSSProperties = {
  height: '80px',
  border: '2px dashed #2a2a2a',
  borderRadius: '6px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: '#555',
  fontSize: '0.85rem',
}

const radioRow: React.CSSProperties = {
  display: 'flex',
  alignItems: 'center',
  gap: '0.5rem',
  color: '#ccc',
  fontSize: '0.875rem',
  cursor: 'pointer',
}

const codeStyle: React.CSSProperties = {
  background: '#2a2a2a',
  padding: '0 4px',
  borderRadius: '3px',
  fontFamily: 'monospace',
  fontSize: '0.85em',
  color: '#c4b5fd',
}
