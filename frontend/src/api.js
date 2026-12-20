const BASE = import.meta.env.VITE_API_BASE || ''

async function req(path, opts) {
  const r = await fetch(BASE + path, opts)
  const body = await r.json()
  if (!r.ok) throw new Error(typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail))
  return body
}

export const getTables = () => req('/api/tables')
export const getExamples = () => req('/api/examples')
export const calculate = (input) =>
  req('/api/calculate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(input) })
