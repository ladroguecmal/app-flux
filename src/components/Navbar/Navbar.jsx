import './Navbar.css'

/*
  États :
  - 'home'    → icônes normales
  - 'capture' → icônes contextuelles (image, valider, annuler)
*/
export default function Navbar({
  state = 'home',
  hasDraft,
  menuOpen,
  onMenuToggle,
  onHome,
  onSettings,
  onSave,
  onCancel,
  onAddImage,
}) {
  return (
    <nav className="navbar">
      {state === 'home' ? (
        <>
          {/* Gauche — accueil */}
          <button
            className="nav-btn"
            onClick={onHome}
          >
            Flux
          </button>

          {/* Centre — + avec menu */}
          <div className="nav-center">
            <button
              className={`nav-add ${menuOpen ? 'nav-add--open' : ''}`}
              onClick={onMenuToggle}
            >
              <span className="nav-add-icon">{menuOpen ? '✕' : '+'}</span>
            </button>
            {hasDraft && !menuOpen && (
              <div className="nav-draft-dot" />
            )}
          </div>

          {/* Droite — paramètres */}
          <button
            className="nav-btn"
            onClick={onSettings}
          >
            ◎
          </button>
        </>
      ) : (
        <>
          {/* Gauche — ajouter image */}
          <button className="nav-btn nav-ctx-btn" onClick={onAddImage}>
            🖼
          </button>

          {/* Centre — valider */}
          <div className="nav-center">
            <button
              className="nav-add nav-add--confirm"
              onClick={onSave}
            >
              <span className="nav-add-icon">✓</span>
            </button>
          </div>

          {/* Droite — annuler */}
          <button className="nav-btn nav-ctx-btn nav-ctx-cancel" onClick={onCancel}>
            ✕
          </button>
        </>
      )}
    </nav>
  )
}
