import { useEffect, useRef, useState } from 'react'
import { detectSpecs } from './detect.js'
import { forgetScan, savedScan, takeScan } from './scan.js'
import { VERDICTS } from './verdicts.js'
import GameCard from './components/GameCard.jsx'
import GameDialog from './components/GameDialog.jsx'
import SpecsForm from './components/SpecsForm.jsx'

const FILTERS = { playable: 'All playable', ...VERDICTS }

function fromScan(scan) {
  return scan && { specs: scan, source: 'scan' }
}

// Read once at startup: taking the scan clears the address bar, and React's
// StrictMode runs state initializers twice.
const firstScan = takeScan()
const firstPC =
  fromScan(firstScan) ??
  (firstScan === null ? null : fromScan(savedScan())) ??
  { specs: detectSpecs(), source: firstScan === null ? 'bad' : 'browser' }

async function fetchGames(query, offset, signal) {
  const response = await fetch('/api/recommendations', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...query, offset }),
    signal,
  })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.json()
}

export default function App() {
  const [pc, setPC] = useState(firstPC)
  const [verdict, setVerdict] = useState('playable')
  const [genre, setGenre] = useState('')
  const [search, setSearch] = useState('')
  const [minScore, setMinScore] = useState(70)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const [selected, setSelected] = useState(null)
  const request = useRef(null)

  const { specs } = pc
  const query = { specs, verdict, genre: genre || null, search, minScore }

  useEffect(() => {
    const onHash = () => {
      const scan = takeScan()
      if (scan) setPC(fromScan(scan))
      else if (scan === null) setPC((old) => ({ ...old, source: 'bad' }))
    }
    addEventListener('hashchange', onHash)
    return () => removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    request.current = controller
    setLoadingMore(false)
    const timer = setTimeout(async () => {
      try {
        const data = await fetchGames(query, 0, controller.signal)
        if (controller.signal.aborted) return
        setResults(data)
        setError(false)
      } catch (err) {
        if (controller.signal.aborted) return
        console.error('Could not load recommendations:', err)
        setError(true)
      }
    }, 250)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [specs, verdict, genre, search, minScore, attempt])

  async function loadMore() {
    const { signal } = request.current
    setLoadingMore(true)
    try {
      const data = await fetchGames(query, results.items.length, signal)
      if (signal.aborted) return
      setResults((old) => ({ ...data, items: [...old.items, ...data.items] }))
    } catch (err) {
      if (signal.aborted) return
      console.error('Could not load more games:', err)
      setError(true)
    }
    setLoadingMore(false)
  }

  function reset() {
    forgetScan()
    setPC({ specs: detectSpecs(), source: 'browser' })
  }

  let content
  if (error) {
    content = (
      <div className="message" role="alert">
        <p>Couldn't load games. Is the server running?</p>
        <button type="button" className="button" onClick={() => setAttempt(attempt + 1)}>
          Try again
        </button>
      </div>
    )
  } else if (!results) {
    content = (
      <div className="message" role="status">
        <div className="spinner" />
        <p>Finding games for your PC…</p>
      </div>
    )
  } else if (results.catalogSize === 0) {
    content = (
      <p className="message" role="status">
        No games downloaded yet. In the backend folder, run{' '}
        <code>.venv\Scripts\python -m app.catalog.refresh</code>
      </p>
    )
  } else if (results.items.length === 0) {
    content = <p className="message" role="status">No games match. Try different filters.</p>
  } else {
    content = (
      <>
        <ol className="grid">
          {results.items.map((r) => (
            <GameCard key={r.game.id} result={r} onOpen={() => setSelected(r)} />
          ))}
        </ol>
        {results.items.length < results.total && (
          <p className="more">
            <button type="button" className="button" disabled={loadingMore} onClick={loadMore}>
              {loadingMore ? 'Loading…' : `Show more (${results.total - results.items.length} left)`}
            </button>
          </p>
        )}
      </>
    )
  }

  return (
    <>
      <header>
        <h1>PC Game Recommender</h1>
        <p>The best games your PC can run, most worth playing first</p>
      </header>
      <main>
        <SpecsForm
          specs={specs}
          source={pc.source}
          onChange={(changed) => setPC({ specs: changed, source: 'edited' })}
          onReset={reset}
        />
        <section aria-labelledby="games-heading">
          <h2 id="games-heading">Most worth playing</h2>
          <p className="hint">
            ★ is the share of positive Steam reviews, adjusted down when there are only a few.
            {results?.catalogSize > 0 && ` Chosen from ${results.catalogSize} popular Steam games.`}
          </p>
          <div className="toolbar">
            <div className="filters" role="group" aria-label="Filter by verdict">
              {Object.entries(FILTERS).map(([key, label]) => (
                <button key={key} type="button" aria-pressed={verdict === key} onClick={() => setVerdict(key)}>
                  {label} {results && `(${results.counts[key] ?? 0})`}
                </button>
              ))}
            </div>
            <div className="filters">
              <select aria-label="Genre" value={genre} onChange={(e) => setGenre(e.target.value)}>
                <option value="">All genres</option>
                {[...new Set([...(results?.genres ?? []), ...(genre ? [genre] : [])])].map((g) => (
                  <option key={g}>{g}</option>
                ))}
              </select>
              <select aria-label="Minimum score" value={minScore} onChange={(e) => setMinScore(Number(e.target.value))}>
                <option value="0">Any score</option>
                <option value="70">★ 70+</option>
                <option value="80">★ 80+</option>
                <option value="90">★ 90+</option>
              </select>
              <input
                type="search" placeholder="Search games" aria-label="Search games" maxLength="100"
                value={search} onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>
          {content}
        </section>
      </main>
      {selected && <GameDialog result={selected} onClose={() => setSelected(null)} />}
    </>
  )
}
