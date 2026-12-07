import { useState } from 'react'

export default function GameImage({ game }) {
  const [failed, setFailed] = useState(false)
  if (!game.image || failed) {
    return <div className="art art-fallback" aria-hidden="true">{game.title}</div>
  }
  return <img className="art" src={game.image} alt="" onError={() => setFailed(true)} />
}
