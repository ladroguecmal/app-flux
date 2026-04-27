import { useState, useEffect, useRef, useCallback } from 'react'
import { useAudio } from '../../hooks/useAudio.js'
import { draftGet, draftSet, draftClear } from '../../lib/storage.js'
import './Capture.css'

// ── Texte animé flottant ──
const FLOATING_HINTS = [
  "Veuillez écrire votre idée ici…",
  "Qu'est-ce qui occupe ton esprit ?",
  "Une pensée à capturer…",
  "Laisse les mots venir…",
  "C'est quoi cette idée ?",
]

function AnimatedHint({ visible }) {
  const [hint] = useState(() => FLOATING_HINTS[Math.floor(Math.random() * FLOATING_HINTS.length)])
  const [pos, setPos] = useState({ x: 20, y: 30 })

  useEffect(() => {
    if (!visible) return
    const interval = setInterval(() => {
      setPos({
        x: 10 + Math.random() * 60,
        y: 20 + Math.random() * 40,
      })
    }, 2800)
    return () => clearInterval(interval)
  }, [visible])

  if (!visible) return null

  return (
    <p
      className="capture-hint"
      style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
    >
      {hint}
    </p>
  )
}

// ── Mini menu flottant au-dessus du + ──
export function CaptureMenu({ onSelect, hasDraft, onDraftOpen }) {
  return (
    <div className="capture-menu">
      {hasDraft && (
        <button className="capture-menu-btn capture-menu-draft" onClick={onDraftOpen} title="Reprendre le brouillon">
          ✦
        </button>
      )}
      <button className="capture-menu-btn" onClick={() => onSelect('text')} title="Écrire">
        ✍️
      </button>
      <button className="capture-menu-btn" onClick={() => onSelect('audio')} title="Dicter">
        🎙
      </button>
    </div>
  )
}

// ── Overlay de capture principal ──
export function CaptureOverlay({ mode, editingThought, onSave, onCancel, onRegisterTriggers, presetTags }) {
  const [text, setText]             = useState('')
  const [tags, setTags]             = useState([])
  const [imageFile, setImageFile]   = useState(null)
  const [imagePreview, setImagePreview] = useState(null)
  const [tagInput, setTagInput]     = useState('')
  const [saving, setSaving]         = useState(false)
  const textareaRef                 = useRef(null)
  const fileRef                     = useRef(null)

  const { isListening, transcript, interim, volume, error, toggleListening, stopListening } = useAudio()

  // ── Nettoyage de l'URL d'image pour éviter les fuites mémoire ──
  useEffect(() => {
    return () => {
      if (imagePreview && imagePreview.startsWith('blob:')) {
        URL.revokeObjectURL(imagePreview)
      }
    }
  }, [imagePreview])

  // ── Pré-remplir si édition ou brouillon ──
  useEffect(() => {
    if (editingThought) {
      setText(editingThought.text || '')
      setTags(editingThought.tags || [])
      if (editingThought.image) setImagePreview(editingThought.image)
    } else {
      const draft = draftGet()
      if (draft && draft.mode === mode) {
        setText(draft.text || '')
        setTags(draft.tags || [])
      }
    }
  }, [editingThought, mode])

  // Autofocus
  useEffect(() => {
    if (mode === 'text' && textareaRef.current) {
      setTimeout(() => textareaRef.current?.focus(), 250)
    }
  }, [mode])

  // Transcription → textarea
  useEffect(() => {
    if (transcript) setText(transcript)
  }, [transcript])

  // Autosave brouillon (uniquement en création)
  useEffect(() => {
    if (!editingThought) {
      if (text.trim()) {
        draftSet({ text, tags, mode })
      } else {
        draftClear() // Supprime le brouillon si le texte est vidé
      }
    }
  }, [text, tags, mode, editingThought])

  const handleSave = useCallback(async () => {
    const finalText = text.trim()
    if (!finalText || saving) return
    setSaving(true)
    try {
      await onSave({ text: finalText, tags, imageFile, type: mode })
      draftClear()
      stopListening()
    } catch (err) {
      console.error("Erreur sauvegarde:", err)
    } finally {
      setSaving(false)
    }
  }, [text, tags, imageFile, mode, onSave, stopListening, saving])

  const handleImage = useCallback(() => fileRef.current?.click(), [])

  useEffect(() => {
    onRegisterTriggers?.({ triggerSave: handleSave, triggerImage: handleImage })
  }, [handleSave, handleImage, onRegisterTriggers])

  const handleCancel = () => {
    stopListening()
    onCancel()
  }

  const addTag = (t) => {
    if (!t) return
    const clean = t.trim().toLowerCase().replace(/^#/, '')
    if (clean && !tags.includes(clean)) {
      setTags(prev => [...prev, clean])
    }
    setTagInput('')
  }
  const removeTag = (t) => setTags(prev => prev.filter(x => x !== t))

  const pickImage = (e) => {
    const file = e.target.files?.[0]
    if (!file) return

    // Libérer l'ancienne URL si c'était un blob local
    if (imagePreview && imagePreview.startsWith('blob:')) {
      URL.revokeObjectURL(imagePreview)
    }

    setImageFile(file)
    setImagePreview(URL.createObjectURL(file))
  }

  const isEditing = !!editingThought
  const showHint = !text && mode === 'text'

  return (
    <div className="capture-overlay">
      <div className="capture-backdrop" onClick={handleCancel} />

      <div className="capture-panel" onClick={e => e.stopPropagation()}>

        {/* En-tête */}
        <div className="capture-header">
          <span className="capture-mode-label">
            {isEditing ? 'Modifier la pensée' : mode === 'text' ? 'Nouvelle pensée' : 'Dictée vocale'}
          </span>
          <button className="capture-close" onClick={handleCancel}>✕</button>
        </div>

        {/* Corps */}
        <div className="capture-body">

          {/* Mode audio */}
          {mode === 'audio' && !isEditing && (
            <div className="capture-audio">
              <button
                className={`rec-btn ${isListening ? 'rec-btn--active' : ''}`}
                onClick={toggleListening}
              >
                {isListening ? '⏹' : '🎙'}
              </button>
              <div className="rec-info">
                <p className="rec-status">
                  {error || (isListening ? 'En écoute…' : 'Appuie pour parler')}
                </p>
                <p className="rec-sub">Français · relance auto</p>
              </div>
              {isListening && (
                <div className="volume-bar-wrap">
                  <div className="volume-bar" style={{ width: `${volume}%` }} />
                </div>
              )}
              {interim && <p className="interim-text">… {interim}</p>}
            </div>
          )}

          {/* Textarea + hint animé */}
          <div className="capture-textarea-wrap">
            <AnimatedHint visible={showHint} />
            <textarea
              ref={textareaRef}
              className={`capture-textarea ${showHint ? 'capture-textarea--hint' : ''}`}
              value={text}
              onChange={e => setText(e.target.value)}
              placeholder=""
              rows={5}
            />
          </div>

          {/* Image */}
          <input ref={fileRef} type="file" accept="image/*" onChange={pickImage} style={{ display: 'none' }} />
          {imagePreview ? (
            <div className="capture-img-preview">
              <img src={imagePreview} alt="" />
              <button className="capture-img-remove" onClick={() => {
                setImageFile(null);
                setImagePreview(null);
                if (fileRef.current) fileRef.current.value = ''; // Reset input file
              }}>✕</button>
            </div>
          ) : (
            <button className="capture-img-btn" onClick={() => fileRef.current?.click()}>+ Image</button>
          )}

          {/* Tags */}
          {tags.length > 0 && (
            <div className="capture-tags-selected">
              {tags.map(t => (
                <span key={t} className="capture-tag-pill" onClick={() => removeTag(t)}>#{t} ×</span>
              ))}
            </div>
          )}

          <div className="capture-tag-row">
            <input
              className="capture-tag-input"
              value={tagInput}
              onChange={e => setTagInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && (e.preventDefault(), addTag(tagInput))}
              placeholder="Ajouter un tag…"
            />
            <button className="capture-tag-add" onClick={() => addTag(tagInput)}>+</button>
          </div>

          <div className="capture-presets">
            {(presetTags || []).filter(t => !tags.includes(t)).map(t => (
              <span key={t} className="capture-preset-tag" onClick={() => addTag(t)}>{t}</span>
            ))}
          </div>

          {/* Bouton enregistrer */}
          <button
            className={`capture-save-btn ${saving ? 'capture-save-btn--saving' : ''}`}
            onClick={handleSave}
            disabled={saving}
          >
            {saving ? '…' : isEditing ? 'Mettre à jour' : 'Enregistrer'}
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Modal brouillon ──
export function DraftModal({ onResume, onDiscard }) {
  const draft = draftGet()
  if (!draft) return null

  return (
    <div className="draft-modal-overlay" onClick={onDiscard}>
      <div className="draft-modal" onClick={e => e.stopPropagation()}>
        <div className="draft-modal-header">
          <h3>✦ Pensée en cours</h3>
          <button className="draft-modal-close" onClick={onDiscard}>✕</button>
        </div>
        <div className="draft-modal-body">
          <p className="draft-modal-text">"{draft.text}"</p>
          {draft.tags?.length > 0 && (
            <div className="draft-modal-tags">
              {draft.tags.map(t => <span key={t} className="draft-tag-pill">#{t}</span>)}
            </div>
          )}
        </div>
        <div className="draft-modal-footer">
          <button className="draft-btn-resume" onClick={onResume}>✏️ Continuer</button>
          <button className="draft-btn-discard" onClick={onDiscard}>🗑 Supprimer</button>
        </div>
      </div>
    </div>
  )
}