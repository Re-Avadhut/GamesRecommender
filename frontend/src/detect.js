// Best-effort hardware detection. null means the browser won't say.

function detectOS() {
  const ua = navigator.userAgent
  // Android claims Linux, and iPads claim to be touch-screen Macs.
  if (/Android|iPhone|iPad|CrOS/.test(ua)) return 'other'
  if (ua.includes('Windows')) return 'windows'
  if (ua.includes('Mac')) return navigator.maxTouchPoints > 1 ? 'other' : 'macos'
  if (ua.includes('Linux')) return 'linux'
  return 'other'
}

// "ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x2504) Direct3D11 ..., D3D11)"
//   -> "NVIDIA GeForce RTX 3060"
function cleanGPU(renderer) {
  const angle = renderer.match(/^ANGLE \([^,]+, (.+), [^,]*\)$/)
  return (angle ? angle[1] : renderer)
    .replace(/^ANGLE Metal Renderer: /, '')
    .replace(/\s*(\(0x[0-9a-f]+\)|Direct3D|OpenGL|\/PCIe).*$/i, '')
    .trim()
    .slice(0, 300)
}

function detectGPU() {
  try {
    // Ask for the discrete GPU on laptops that have two.
    const gl = document
      .createElement('canvas')
      .getContext('webgl', { powerPreference: 'high-performance' })
    if (!gl) return null
    const info = gl.getExtension('WEBGL_debug_renderer_info')
    const renderer = gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER)
    gl.getExtension('WEBGL_lose_context')?.loseContext()
    return renderer ? cleanGPU(renderer) : null
  } catch {
    return null
  }
}

export function detectSpecs() {
  const ram = navigator.deviceMemory ?? null
  return {
    cpu: null,
    vram: null,
    threads: navigator.hardwareConcurrency ?? null,
    ram,
    ramEstimated: ram !== null,
    gpu: detectGPU(),
    os: detectOS(),
  }
}
