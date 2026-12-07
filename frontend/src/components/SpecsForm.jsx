function toNumber(text, max) {
  const n = Number(text)
  return n > 0 && n <= max ? n : null
}

const HINTS = {
  scan: 'Exact specs from the PC scan.',
  bad: "That scan link couldn't be read. Run the scanner again, or enter your specs below.",
  browser: 'These are your browser’s guesses. Scan your PC for exact results, or correct anything that looks off.',
  edited: 'Using the specs you entered.',
}

export default function SpecsForm({ specs, source, onChange, onReset }) {
  const set = (changes) => onChange({ ...specs, ...changes })

  return (
    <section className="panel" aria-labelledby="specs-heading">
      <div className="panel-head">
        <h2 id="specs-heading">Your PC</h2>
        <div className="actions">
          {source !== 'browser' && source !== 'bad' && (
            <button type="button" className="button quiet" onClick={onReset}>Reset</button>
          )}
          {specs.os === 'windows' && (
            <a className="button" href="/api/scanner" download="pc-scan.exe">Scan my PC</a>
          )}
        </div>
      </div>
      {source !== 'scan' && specs.os === 'windows' && (
        <p className="hint">
          <strong>Scan my PC</strong> downloads a small program. Open it and it brings your specs back here.
          If Windows warns about an unknown publisher, choose <em>More info</em>, then <em>Run anyway</em>.
          It installs nothing.
        </p>
      )}
      <form className="specs" onSubmit={(e) => e.preventDefault()}>
        <label className="wide">
          Processor
          <input
            type="text" maxLength="200" placeholder="e.g. Intel Core i5-12400" spellCheck="false"
            value={specs.cpu ?? ''}
            onChange={(e) => set({ cpu: e.target.value || null })}
          />
        </label>
        <label className="wide">
          Graphics
          <input
            type="text" maxLength="500" placeholder="e.g. GeForce RTX 3060" spellCheck="false"
            value={specs.gpu ?? ''}
            // The detected video memory belonged to the old card.
            onChange={(e) => set({ gpu: e.target.value || null, vram: null })}
          />
        </label>
        <label>
          CPU threads
          <input
            type="number" min="1" max="1024" step="1" placeholder="Unknown"
            value={specs.threads ?? ''}
            onChange={(e) => set({ threads: Math.floor(toNumber(e.target.value, 1024)) || null })}
          />
        </label>
        <label>
          Memory (GB)
          <input
            type="number" min="1" max="4096" step="any" placeholder="Unknown"
            value={specs.ram ?? ''}
            onChange={(e) => set({ ram: toNumber(e.target.value, 4096), ramEstimated: false })}
          />
        </label>
        <label>
          Video memory (GB)
          <input
            type="number" min="1" max="1024" step="any" placeholder="Unknown / shared"
            value={specs.vram ?? ''}
            onChange={(e) => set({ vram: toNumber(e.target.value, 1024) })}
          />
        </label>
        <label>
          Operating system
          <select value={specs.os} onChange={(e) => set({ os: e.target.value })}>
            <option value="windows">Windows</option>
            <option value="macos">macOS</option>
            <option value="linux">Linux</option>
            <option value="other">Other</option>
          </select>
        </label>
      </form>
      <p className="hint" role="status">{HINTS[source]}</p>
    </section>
  )
}
