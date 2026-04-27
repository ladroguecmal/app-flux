import { useMemo } from 'react'
import './Grid.css'

const HEIGHTS = [220, 280, 200, 265, 300, 235, 190, 270, 250, 210]

export default function Grid({ thoughts, onOpen, activeTag, search }) {
  const filtered = useMemo(() => {
    return thoughts.filter(t => {
      const matchTag = activeTag === 'tous' || t.tags?.includes(activeTag)
      const matchSearch = !search ||
        t.text.toLowerCase().includes(search.toLowerCase()) ||
        t.tags?.some(tag => tag.toLowerCase().includes(search.toLowerCase()))
      return matchTag && matchSearch
    })
  }, [thoughts, activeTag, search])

  // Répartir en deux colonnes
  const [left, right] = useMemo(() => {
    const l = [], r = []
    filtered.forEach((t, i) => (i % 2 === 0 ? l : r).push({ thought: t, idx: i }))
    return [l, r]
  }, [filtered])

  if (filtered.length === 0) {
    return (
      <div className="grid-empty">
        <p className="grid-empty-title">Silence.</p>
        <p className="grid-empty-sub">Aucune pensée pour l'instant</p>
        <p className="grid-empty-hint">Appuie sur + pour commencer</p>
      </div>
    )
  }

  return (
    <div className="grid-wrap">
      <div className="grid-inner">
        <div className="grid-col grid-col--left">
          {left.map(({ thought, idx }) => (
            <Card key={thought.id} thought={thought} idx={idx} onOpen={onOpen} />
          ))}
        </div>
        <div className="grid-col grid-col--right">
          {right.map(({ thought, idx }) => (
            <Card key={thought.id} thought={thought} idx={idx} onOpen={onOpen} />
          ))}
        </div>
      </div>
    </div>
  )
}

function Card({ thought, idx, onOpen }) {
  const height = HEIGHTS[idx % HEIGHTS.length]
  const tag = thought.tags?.[0] || ''
  const date = thought.created_at?.slice(0, 10) || ''
  const isVocal = thought.type === 'audio'

  return (
    <div
      className={`card ${isVocal ? 'card--vocal' : ''}`}
      style={{ height: `${height}px`, animationDelay: `${(idx % 6) * 55}ms` }}
      onClick={() => onOpen(thought)}
    >
      {thought.image && (
        <>
          <img className="card-bg" src={thought.image} alt="" />
          <div className="card-overlay" />
        </>
      )}

      <div className="card-inner">
        {/* Indicateur vocal */}
        {isVocal && (
          <div className="card-vocal-badge">
            <span className="card-vocal-icon">🎙</span>
            <div className="card-waveform">
              {[...Array(5)].map((_, i) => (
                <span key={i} className="card-wave-bar" style={{ animationDelay: `${i * 0.12}s` }} />
              ))}
            </div>
          </div>
        )}

        <p className="card-text">{thought.text}</p>
        <div className="card-meta">
          {tag && <span className="card-tag">#{tag}</span>}
          <span className="card-date">{date}</span>
        </div>
      </div>

      <span className="card-num">{String(idx + 1).padStart(2, '0')}</span>
    </div>
  )
}
