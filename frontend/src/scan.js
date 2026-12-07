// Results from pc-scan.exe, which opens this site at /#pc=<base64url JSON>.
// Anyone can craft such a link, so every field is checked.

const KEY = 'pc-scan'

const number = (value, max) =>
  typeof value === 'number' && value > 0 && value <= max ? value : null
const text = (value, max) =>
  typeof value === 'string' && value.trim() ? value.trim().slice(0, max) : null

function decode(data) {
  try {
    const bytes = Uint8Array.from(atob(data.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))
    const raw = JSON.parse(new TextDecoder().decode(bytes))
    if (raw?.v !== 1) return null
    const threads = number(raw.threads, 1024)
    return {
      cpu: text(raw.cpu, 200),
      threads: threads && (Math.floor(threads) || null),
      ram: number(raw.ram, 4096),
      ramEstimated: false,
      gpu: text(raw.gpu, 500),
      vram: number(raw.vram, 1024),
      os: 'windows',
    }
  } catch {
    return null
  }
}

/** Takes a scan out of the address bar. Returns specs, null if unreadable, or undefined if there's none. */
export function takeScan() {
  if (!location.hash.startsWith('#pc=')) return undefined
  const data = location.hash.slice(4)
  history.replaceState(null, '', location.pathname + location.search)
  const specs = decode(data)
  if (specs) {
    try { localStorage.setItem(KEY, data) } catch { /* private browsing */ }
  }
  return specs
}

export function savedScan() {
  try {
    const data = localStorage.getItem(KEY)
    return data ? decode(data) : null
  } catch {
    return null
  }
}

export function forgetScan() {
  try { localStorage.removeItem(KEY) } catch { /* private browsing */ }
}
