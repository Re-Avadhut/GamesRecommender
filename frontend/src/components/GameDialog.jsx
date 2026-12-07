import { useEffect, useRef } from 'react'
import GameImage from './GameImage.jsx'
import { VERDICTS } from '../verdicts.js'

const MARK = { pass: '✓', fail: '✗', unknown: '?' }
const LABEL = { pass: 'Pass', fail: 'Fail', unknown: 'Unknown' }

function Requirement({ text, status }) {
  if (!text) return <td>–</td>
  return (
    <td>
      <span className={`status ${status}`} role="img" aria-label={LABEL[status]}>{MARK[status]}</span> {text}
    </td>
  )
}

export default function GameDialog({ result, onClose }) {
  const ref = useRef(null)
  const { game, verdict, checks, rank } = result

  useEffect(() => {
    if (!ref.current.open) ref.current.showModal()
  }, [])

  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-labelledby="dialog-title"
      onClose={onClose}
      // The content fills the dialog, so only backdrop clicks target it.
      onClick={(e) => e.target === e.currentTarget && e.currentTarget.close()}
    >
      <div className="dialog-body">
        <button type="button" className="close" aria-label="Close" onClick={() => ref.current.close()}>
          ×
        </button>
        <GameImage game={game} />
        <h2 id="dialog-title">#{rank} {game.title}</h2>
        <p className="card-meta">
          <span className={`badge ${verdict}`}>{VERDICTS[verdict]}</span>
          <span className="score">★ {Math.round(game.score)}</span>
          <span>{game.positive}% of {game.reviews.toLocaleString()} reviews positive</span>
          {game.metacritic && <span>Metacritic {game.metacritic}</span>}
          {game.price && <span>{game.price}</span>}
        </p>
        <p>{game.description}</p>
        <div className="table-scroll" tabIndex="0" role="group" aria-label="Requirements">
          <table>
            <thead>
              <tr>
                <td />
                <th scope="col">Your PC</th>
                <th scope="col">Minimum</th>
                <th scope="col">Recommended</th>
              </tr>
            </thead>
            <tbody>
              {checks.map((c) => (
                <tr key={c.name}>
                  <th scope="row">{c.name}</th>
                  <td>{c.actual}</td>
                  <Requirement text={c.minimum} status={c.minimumStatus} />
                  <Requirement text={c.recommended} status={c.recommendedStatus} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="hint">Estimated from the requirements on Steam.</p>
        <p><a className="button" href={game.url} target="_blank" rel="noreferrer">View on Steam</a></p>
      </div>
    </dialog>
  )
}
