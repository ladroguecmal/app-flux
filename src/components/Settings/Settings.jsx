import { useState } from 'react'
import { tagsGet, tagsSet } from '../../lib/storage.js'
import './Settings.css'

export default function Settings({ thoughts, onExport, onClose }) {
  const [presetTags, setPresetTags] = useState(tagsGet)
  const [newTag, setNewTag]         = useState('')
  const [saved, setSaved]           = useState(false)

  const addTag = () => {
    const t = newTag.trim().toLowerCase()
    if (!t || presetTags.includes(t)) return
    const next = [...presetTags, t]
    setPresetTags(next)
    tagsSet(next)
    setNewTag('')
  }

  const removeTag = (t) => {
    const next = presetTags.filter(x => x !== t)
    setPresetTags(next)
    tagsSet(next)
  }

  return (
    <div className="settings">
      <div className="settings-header">
        <button className="settings-back" onClick={onClose}>←</button>
        <h2 className="settings-title">Paramètres</h2>
      </div>

      <div className="settings-body">

        {/* Tags prédéfinis */}
        <section className="settings-section">
          <p className="settings-section-label">Tags prédéfinis</p>
          <div className="settings-tags">
            {presetTags.map(t => (
              <div key={t} className="settings-tag">
                <span>#{t}</span>
                <button onClick={() => removeTag(t)}>×</button>
              </div>
            ))}
          </div>
          <div className="settings-tag-row">
            <input
              className="settings-tag-input"
              value={newTag}
              onChange={e => setNewTag(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && addTag()}
              placeholder="Nouveau tag…"
            />
            <button className="settings-tag-add" onClick={addTag}>+</button>
          </div>
        </section>

        {/* Données */}
        <section className="settings-section">
          <div className="settings-section-header">
            <p className="settings-section-label">Données</p>
            <span className="settings-count">{thoughts.length} pensée{thoughts.length > 1 ? 's' : ''}</span>
          </div>
          <button className="settings-export-btn" onClick={onExport}>
            Exporter .txt
          </button>
        </section>

        {/* À propos */}
        <section className="settings-section">
          <p className="settings-section-label">À propos</p>
          <p className="settings-about">
            Flux de Pensées v4.0<br />
            Stockage local · Voix · Supabase
          </p>
        </section>
      </div>
    </div>
  )
}
