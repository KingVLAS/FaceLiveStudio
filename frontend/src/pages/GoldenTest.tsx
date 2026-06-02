import { useEffect, useRef, useState } from 'react'
import {
  getGoldenTestStatus,
  getGoldenTestSourcePreviewUrl,
  getGoldenTestResultUrl,
  runGoldenTest,
} from '../api/api'

// ── Types ─────────────────────────────────────────────────────────────────────
interface Status {
  source_default_exists: boolean
  source_default_path: string | null
  source_candidates_checked: { path: string; exists: boolean }[]
  model_exists: boolean
  model_path: string
  insightface_available: boolean
  onnxruntime_available: boolean
  onnx_providers: string[]
  ready: boolean
  missing_requirements: string[]
}

type StepId =
  | 'idle' | 'validating' | 'detecting_source' | 'detecting_target'
  | 'loading_model' | 'swapping' | 'saving' | 'done' | 'error'

const STEP_LABELS: Record<StepId, string> = {
  idle: '',
  validating: 'Validando imágenes...',
  detecting_source: 'Detectando rostro source...',
  detecting_target: 'Detectando rostro target...',
  loading_model: 'Cargando modelo ONNX...',
  swapping: 'Ejecutando face swap...',
  saving: 'Guardando resultado...',
  done: 'Completado',
  error: 'Error',
}

// ── Component ─────────────────────────────────────────────────────────────────
export default function GoldenTest() {
  const [sysStatus, setSysStatus] = useState<Status | null>(null)
  const [loadingStatus, setLoadingStatus] = useState(true)

  const [targetFile, setTargetFile] = useState<File | null>(null)
  const [targetPreview, setTargetPreview] = useState<string | null>(null)
  const [sourceFile, setSourceFile] = useState<File | null>(null)
  const [sourcePreview, setSourcePreview] = useState<string | null>(null)
  const [useCustomSource, setUseCustomSource] = useState(false)

  const [authorized, setAuthorized] = useState(false)
  const [step, setStep] = useState<StepId>('idle')
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [result, setResult] = useState<{ testId: string; warnings: string[]; ms: number } | null>(null)

  const sourceInputRef = useRef<HTMLInputElement>(null)
  const targetInputRef = useRef<HTMLInputElement>(null)

  // Load system status
  useEffect(() => {
    getGoldenTestStatus()
      .then(setSysStatus)
      .catch(() => setSysStatus(null))
      .finally(() => setLoadingStatus(false))
  }, [])

  // Default source preview URL (from backend)
  const defaultSrcUrl = getGoldenTestSourcePreviewUrl()

  function handleTargetChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null
    setTargetFile(f)
    setTargetPreview(f ? URL.createObjectURL(f) : null)
  }

  function handleSourceChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0] ?? null
    setSourceFile(f)
    setSourcePreview(f ? URL.createObjectURL(f) : null)
  }

  async function handleRun() {
    if (!authorized) { setErrorMsg('Debes confirmar la autorización.'); return }
    if (!targetFile) { setErrorMsg('Sube una imagen target.'); return }
    if (useCustomSource && !sourceFile) { setErrorMsg('Sube una imagen source o desactiva "Cambiar source".'); return }
    if (!sysStatus?.source_default_exists && !useCustomSource) {
      setErrorMsg('No se encontró micara en el Escritorio. Usa "Cambiar source" para subir manualmente.')
      return
    }

    setErrorMsg(null)
    setResult(null)

    const fd = new FormData()
    fd.append('target_image', targetFile)
    if (useCustomSource && sourceFile) fd.append('source_image', sourceFile)
    fd.append('authorization_confirmed', 'true')

    // Simulate step progression (backend does all at once, but we show progress)
    const steps: StepId[] = ['validating', 'detecting_source', 'detecting_target', 'loading_model', 'swapping', 'saving']
    let i = 0
    setStep(steps[0])
    const timer = setInterval(() => {
      i++
      if (i < steps.length) setStep(steps[i])
    }, 1400)

    try {
      const data = await runGoldenTest(fd)
      clearInterval(timer)
      setStep('done')
      setResult({ testId: data.test_id, warnings: data.warnings ?? [], ms: data.processing_time_ms })
    } catch (err: unknown) {
      clearInterval(timer)
      setStep('error')
      setErrorMsg(err instanceof Error ? err.message : String(err))
    }
  }

  const canRun =
    authorized &&
    !!targetFile &&
    (sysStatus?.source_default_exists || (useCustomSource && !!sourceFile)) &&
    sysStatus?.model_exists === true &&
    sysStatus?.insightface_available === true

  const running = !['idle', 'done', 'error'].includes(step)

  return (
    <div style={{ padding: '2rem', maxWidth: '1000px' }}>
      <h1 style={{ fontSize: '1.5rem', marginBottom: '0.25rem' }}>Prueba de Oro — Face Swap Foto a Foto</h1>
      <p style={{ color: '#888', marginBottom: '1.5rem', fontSize: '0.9rem' }}>
        Face swap real con InsightFace + inswapper_128.onnx
      </p>

      {/* System status banner */}
      {loadingStatus ? (
        <Pill color="#facc15">Verificando sistema...</Pill>
      ) : sysStatus?.ready ? (
        <Pill color="#4ade80">Sistema listo ✓</Pill>
      ) : (
        <div style={{ background: '#2a1515', border: '1px solid #f87171', borderRadius: '8px', padding: '1rem', marginBottom: '1.5rem' }}>
          <p style={{ color: '#f87171', margin: '0 0 0.5rem', fontWeight: 600 }}>Faltan requisitos:</p>
          <ul style={{ margin: 0, paddingLeft: '1.2rem', color: '#fca5a5', fontSize: '0.9rem' }}>
            {sysStatus?.missing_requirements.map(m => <li key={m}>{m}</li>)}
          </ul>
        </div>
      )}

      {/* Two-column layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
        {/* SOURCE */}
        <Card title="Mi rostro source">
          {!useCustomSource ? (
            <>
              {sysStatus?.source_default_exists ? (
                <>
                  <StatusTag ok>Source encontrado: {sysStatus.source_default_path?.split('\\').pop()}</StatusTag>
                  <img
                    src={defaultSrcUrl}
                    alt="source"
                    style={imgStyle}
                    onError={e => { (e.target as HTMLImageElement).style.display = 'none' }}
                  />
                </>
              ) : (
                <StatusTag ok={false}>No se encontró micara en el Escritorio</StatusTag>
              )}
              <button style={btnSecondary} onClick={() => setUseCustomSource(true)}>
                Cambiar source
              </button>
            </>
          ) : (
            <>
              <StatusTag ok>Fuente manual</StatusTag>
              {sourcePreview && <img src={sourcePreview} alt="source" style={imgStyle} />}
              <button style={btnSecondary} onClick={() => sourceInputRef.current?.click()}>
                {sourceFile ? 'Cambiar imagen' : 'Seleccionar imagen source'}
              </button>
              <input ref={sourceInputRef} type="file" accept=".jpg,.jpeg,.png,.webp" hidden onChange={handleSourceChange} />
              <button style={{ ...btnSecondary, marginTop: '0.5rem', color: '#888' }} onClick={() => { setUseCustomSource(false); setSourceFile(null); setSourcePreview(null) }}>
                Usar micara del Escritorio
              </button>
            </>
          )}
        </Card>

        {/* TARGET */}
        <Card title="Imagen target (autorizada)">
          {targetPreview
            ? <img src={targetPreview} alt="target" style={imgStyle} />
            : <div style={dropZone}>Arrastra una imagen o usa el botón</div>
          }
          <button style={btnSecondary} onClick={() => targetInputRef.current?.click()}>
            {targetFile ? 'Cambiar target' : 'Seleccionar imagen target'}
          </button>
          <input ref={targetInputRef} type="file" accept=".jpg,.jpeg,.png,.webp" hidden onChange={handleTargetChange} />
        </Card>
      </div>

      {/* Authorization */}
      <label style={{ display: 'flex', alignItems: 'flex-start', gap: '0.75rem', cursor: 'pointer', marginBottom: '1.25rem', background: '#1a1a2e', padding: '1rem', borderRadius: '8px' }}>
        <input
          type="checkbox"
          checked={authorized}
          onChange={e => setAuthorized(e.target.checked)}
          style={{ width: '18px', height: '18px', marginTop: '2px', flexShrink: 0 }}
        />
        <span style={{ color: '#c4b5fd', fontSize: '0.9rem' }}>
          Confirmo que tengo autorización para usar estas imágenes y que su uso cumple con las leyes aplicables de privacidad y derechos de imagen.
        </span>
      </label>

      {/* Run button */}
      <button
        style={{ ...btnPrimary, opacity: canRun && !running ? 1 : 0.45, cursor: canRun && !running ? 'pointer' : 'not-allowed' }}
        onClick={handleRun}
        disabled={!canRun || running}
      >
        {running ? STEP_LABELS[step] : 'Ejecutar Prueba de Oro'}
      </button>

      {/* Progress */}
      {running && (
        <div style={{ marginTop: '1rem' }}>
          <ProgressBar step={step} />
        </div>
      )}

      {/* Error */}
      {errorMsg && (
        <div style={{ marginTop: '1rem', background: '#2a1515', border: '1px solid #f87171', borderRadius: '8px', padding: '1rem', color: '#fca5a5' }}>
          <strong>Error:</strong> {errorMsg}
        </div>
      )}

      {/* Warnings */}
      {result?.warnings.length ? (
        <div style={{ marginTop: '1rem', background: '#1a1a15', border: '1px solid #facc15', borderRadius: '8px', padding: '0.75rem', color: '#fde68a', fontSize: '0.85rem' }}>
          {result.warnings.map(w => <p key={w} style={{ margin: '0.2rem 0' }}>⚠ {w}</p>)}
        </div>
      ) : null}

      {/* Result */}
      {step === 'done' && result && (
        <div style={{ marginTop: '1.5rem' }}>
          <h2 style={{ fontSize: '1.1rem', marginBottom: '0.75rem', color: '#4ade80' }}>Resultado ✓ ({result.ms} ms)</h2>
          <img
            src={getGoldenTestResultUrl(result.testId)}
            alt="resultado"
            style={{ ...imgStyle, maxWidth: '480px', borderColor: '#4ade80' }}
          />
          <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
            <a
              href={getGoldenTestResultUrl(result.testId)}
              target="_blank"
              rel="noreferrer"
              style={btnSecondary as React.CSSProperties}
            >
              Abrir resultado
            </a>
            <a
              href={getGoldenTestResultUrl(result.testId)}
              download={`facelive_result_${result.testId}.jpg`}
              style={btnSecondary as React.CSSProperties}
            >
              Descargar resultado
            </a>
          </div>
          <p style={{ color: '#555', fontSize: '0.8rem', marginTop: '0.5rem' }}>
            Guardado en: local_data/golden_tests/{result.testId}/result.jpg
          </p>
        </div>
      )}
    </div>
  )
}

// ── Sub-components ────────────────────────────────────────────────────────────
function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ background: '#141414', border: '1px solid #2a2a2a', borderRadius: '10px', padding: '1.25rem' }}>
      <h3 style={{ margin: '0 0 1rem', fontSize: '1rem', color: '#aaa' }}>{title}</h3>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        {children}
      </div>
    </div>
  )
}

function Pill({ color, children }: { color: string; children: React.ReactNode }) {
  return (
    <div style={{ display: 'inline-block', background: color + '22', border: `1px solid ${color}`, borderRadius: '6px', padding: '0.4rem 0.75rem', color, fontSize: '0.85rem', marginBottom: '1.25rem' }}>
      {children}
    </div>
  )
}

function StatusTag({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <div style={{ fontSize: '0.8rem', color: ok ? '#4ade80' : '#f87171', padding: '0.3rem 0' }}>
      {ok ? '✓' : '✗'} {children}
    </div>
  )
}

const STEPS_ORDER: StepId[] = ['validating', 'detecting_source', 'detecting_target', 'loading_model', 'swapping', 'saving']

function ProgressBar({ step }: { step: StepId }) {
  const idx = STEPS_ORDER.indexOf(step)
  return (
    <div>
      {STEPS_ORDER.map((s, i) => (
        <div key={s} style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.35rem', opacity: i > idx ? 0.35 : 1 }}>
          <span style={{ fontSize: '0.85rem', color: i < idx ? '#4ade80' : i === idx ? '#facc15' : '#555' }}>
            {i < idx ? '✓' : i === idx ? '→' : '○'}
          </span>
          <span style={{ fontSize: '0.85rem', color: i === idx ? '#facc15' : i < idx ? '#4ade80' : '#555' }}>
            {STEP_LABELS[s]}
          </span>
        </div>
      ))}
    </div>
  )
}

// ── Styles ────────────────────────────────────────────────────────────────────
const imgStyle: React.CSSProperties = {
  width: '100%',
  maxHeight: '220px',
  objectFit: 'cover',
  borderRadius: '6px',
  border: '1px solid #2a2a2a',
}

const dropZone: React.CSSProperties = {
  height: '120px',
  border: '2px dashed #2a2a2a',
  borderRadius: '6px',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  color: '#555',
  fontSize: '0.85rem',
}

const btnPrimary: React.CSSProperties = {
  background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
  color: '#fff',
  border: 'none',
  borderRadius: '8px',
  padding: '0.75rem 2rem',
  fontSize: '1rem',
  fontWeight: 600,
  cursor: 'pointer',
  width: '100%',
}

const btnSecondary: React.CSSProperties = {
  background: '#1f1f1f',
  color: '#c4b5fd',
  border: '1px solid #3f3f5f',
  borderRadius: '6px',
  padding: '0.5rem 1rem',
  fontSize: '0.85rem',
  cursor: 'pointer',
  textDecoration: 'none',
  display: 'inline-block',
}
