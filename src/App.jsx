import { useState, useRef, useCallback } from 'react'
import Grid from './components/Grid/Grid.jsx'
import Navbar from './components/Navbar/Navbar.jsx'
import { CaptureOverlay, CaptureMenu, DraftModal } from './components/Capture/Capture.jsx'
import Modal from './components/Modal/Modal.jsx'
import Settings from './components/Settings/Settings.jsx'
import { useThoughts } from './hooks/useThoughts.js'
import { draftGet, draftClear, tagsGet } from './lib/storage.js'
import './styles/variables.css'
import './App.css'

export default function App() {
  // ── Vues ──
  const [view, setView] = useState('home') // 'home' | 'settings'

  // ── Capture ──
  const [menuOpen, setMenuOpen]         = useState(false)
  const [captureMode, setCaptureMode]   = useState(null) // null | 'text' | 'audio'
  const [editingThought, setEditingThought] = useState(null) // pensée en cours d'édition
  const [draftModalOpen, setDraftModalOpen] = useState(false)

  // ── Modal détail ──
  const [selectedThought, setSelectedThought] = useState(null)
  const [confirmDelete, setConfirmDelete]      = useState(null)

  // ── Filtre / recherche ──
  const [activeTag, setActiveTag] = useState('tous')
  const [search, setSearch]       = useState('')
  const [searchOpen, setSearchOpen] = useState(false)

  // ── Préset tags ──
  const [presetTags] = useState(tagsGet)

  // ── Données ──
  const { thoughts, addThought, updateThought, deleteThought, exportTxt } = useThoughts(null)

  // ── Toast ──
  const [toast, setToast] = useState(null)
  const toastTimer = useRef(null)

  const showToast = useCallback((msg) => {
    setToast(msg)
    clearTimeout(toastTimer.current)
    toastTimer.current = setTimeout(() => setToast(null), 2500)
  }, [])

  // ── Triggers internes depuis la navbar contextuelle ──
  // On passe des callbacks via state plutôt qu'un ref sur un composant non-forwardRef
  const [navbarTriggers, setNavbarTriggers] = useState({
    triggerSave: null,
    triggerImage: null,
  })

  const registerTriggers = useCallback((triggers) => {
    setNavbarTriggers(triggers)
  }, [])

  // ─────────────────────────────────────────
  // Handlers capture
  // ─────────────────────────────────────────
  const handleMenuToggle = () => {
    const draft = draftGet()
    if (draft && !menuOpen) {
      setDraftModalOpen(true)
      return
    }
    setMenuOpen(prev => !prev)
  }

  const handleSelectMode = (mode) => {
    setMenuOpen(false)
    setEditingThought(null)
    setCaptureMode(mode)
  }

  const handleSave = async (payload) => {
    if (editingThought) {
      await updateThought(editingThought.id, {
        text: payload.text,
        tags: payload.tags,
        image: payload.imageFile ? payload.imageFile : editingThought.image,
      })
      showToast('Pensée mise à jour')
    } else {
      await addThought(payload)
      showToast('Pensée enregistrée')
    }
    setCaptureMode(null)
    setEditingThought(null)
    draftClear()
  }

  const handleCancel = () => {
    setCaptureMode(null)
    setEditingThought(null)
    setMenuOpen(false)
  }

  const handleDraftResume = () => {
    setDraftModalOpen(false)
    const draft = draftGet()
    setCaptureMode(draft?.mode || 'text')
  }

  const handleDraftDiscard = () => {
    draftClear()
    setDraftModalOpen(false)
    setMenuOpen(true)
  }

  // ─────────────────────────────────────────
  // Handlers modal
  // ─────────────────────────────────────────
  const handleEdit = (thought) => {
    setSelectedThought(null)
    setEditingThought(thought)   // FIX : on passe la pensée pour pré-remplir
    setCaptureMode('text')
  }

  const handleDeleteRequest = (thought) => {
    setSelectedThought(null)
    setConfirmDelete(thought)
  }

  const handleDeleteConfirm = async () => {
    if (!confirmDelete) return
    await deleteThought(confirmDelete.id)
    setConfirmDelete(null)
    showToast('Pensée supprimée')
  }

  // ─────────────────────────────────────────
  // Tous les tags disponibles
  // ─────────────────────────────────────────
  const allTags = ['tous', ...Array.from(new Set(thoughts.flatMap(t => t.tags || [])))]

  // ─────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────
  const isCapturing = !!captureMode

  return (
    <div className="app">

      {/* ── Page Settings ── */}
      {view === 'settings' && (
        <Settings
          thoughts={thoughts}
          onExport={exportTxt}
          onClose={() => setView('home')}
        />
      )}

      {/* ── Page Home ── */}
      {view === 'home' && (
        <>
          {/* Header */}
          <header className="app-header">
            <div className="app-top-bar">
              <h1 className="app-title">Flux <em>de pensées</em></h1>
              <div className="app-top-right">
                <button
                  className="app-search-toggle"
                  onClick={() => { setSearchOpen(p => !p); setSearch('') }}
                >
                  ⌕
                </button>
                <span className="app-count">{thoughts.length}</span>
              </div>
            </div>

            {/* Recherche */}
            {searchOpen && (
              <input
                className="app-search"
                autoFocus
                value={search}
                onChange={e => setSearch(e.target.value)}
                placeholder="Rechercher…"
              />
            )}

            {/* Tags */}
            <div className="app-tags-bar">
              {allTags.map(t => (
                <button
                  key={t}
                  className={`app-tag-btn ${activeTag === t ? 'app-tag-btn--active' : ''}`}
                  onClick={() => setActiveTag(t)}
                >
                  {t === 'tous' ? 'Tous' : `#${t}`}
                </button>
              ))}
            </div>
          </header>

          {/* Grille */}
          <Grid
            thoughts={thoughts}
            onOpen={setSelectedThought}
            activeTag={activeTag}
            search={search}
          />
        </>
      )}

      {/* ── Navbar ── */}
      <div className="navbar-wrap">
        {/* Menu flottant */}
        {menuOpen && !isCapturing && (
          <CaptureMenu
            onSelect={handleSelectMode}
            hasDraft={!!draftGet()}
            onDraftOpen={() => { setMenuOpen(false); setDraftModalOpen(true) }}
          />
        )}

        <Navbar
          state={isCapturing ? 'capture' : 'home'}
          hasDraft={!!draftGet()}
          menuOpen={menuOpen}
          onMenuToggle={handleMenuToggle}
          onHome={() => { setView('home'); setMenuOpen(false) }}
          onSettings={() => { setView('settings'); setMenuOpen(false) }}
          onSave={() => navbarTriggers.triggerSave?.()}
          onCancel={handleCancel}
          onAddImage={() => navbarTriggers.triggerImage?.()}
        />
      </div>

      {/* ── Overlay de capture ── */}
      {isCapturing && (
        <CaptureOverlay
          mode={captureMode}
          editingThought={editingThought}   // FIX : pré-remplissage édition
          onSave={handleSave}
          onCancel={handleCancel}
          onRegisterTriggers={registerTriggers}  // FIX : remplace le ref
          presetTags={presetTags}
        />
      )}

      {/* ── Modal brouillon ── */}
      {draftModalOpen && (
        <DraftModal
          onResume={handleDraftResume}
          onDiscard={handleDraftDiscard}
        />
      )}

      {/* ── Modal détail ── */}
      {selectedThought && (
        <Modal
          thought={selectedThought}
          onClose={() => setSelectedThought(null)}
          onEdit={handleEdit}
          onDelete={handleDeleteRequest}
        />
      )}

      {/* ── Confirm suppression ── */}
      {confirmDelete && (
        <div className="confirm-overlay" onClick={() => setConfirmDelete(null)}>
          <div className="confirm" onClick={e => e.stopPropagation()}>
            <p className="confirm-msg">Supprimer cette pensée ?</p>
            <div className="confirm-actions">
              <button className="confirm-no" onClick={() => setConfirmDelete(null)}>Annuler</button>
              <button className="confirm-yes" onClick={handleDeleteConfirm}>Supprimer</button>
            </div>
          </div>
        </div>
      )}

      {/* ── Toast ── */}
      {toast && <div className="toast">{toast}</div>}
    </div>
  )
}
