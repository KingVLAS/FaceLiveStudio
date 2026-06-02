const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function getHealth() {
  const r = await fetch(`${BASE}/health`)
  return r.json()
}

export async function getGoldenTestStatus() {
  const r = await fetch(`${BASE}/golden-test/status`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export function getGoldenTestSourcePreviewUrl() {
  return `${BASE}/golden-test/source-preview`
}

export function getGoldenTestResultUrl(testId: string) {
  return `${BASE}/golden-test/result/${testId}`
}

export async function runGoldenTest(formData: FormData) {
  const r = await fetch(`${BASE}/golden-test/run`, {
    method: 'POST',
    body: formData,
  })
  const data = await r.json()
  if (!r.ok) {
    const msg = data?.detail || `Error ${r.status}`
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}
