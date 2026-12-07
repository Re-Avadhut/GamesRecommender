import GameImage from './GameImage.jsx'
import { VERDICTS } from '../verdicts.js'

export default function GameCard({ result, onOpen }) {
  const { game, verdict, rank } = result
  return (
    <li>
      <button type="button" className="card" onClick={onOpen}>
        <GameImage game={game} />
        <span className="rank">#{rank}</span>
        <span className="card-body">
          <span className="card-title">{game.title}</span>
          <span className="card-meta">
            <span className={`badge ${verdict}`}>{VERDICTS[verdict]}</span>
            <span className="score">★ {Math.round(game.score)}</span>
            {game.price && <span>{game.price}</span>}
          </span>
          <span className="card-desc">{game.genres.slice(0, 3).join(' · ')}</span>
        </span>
      </button>
    </li>
  )
}
