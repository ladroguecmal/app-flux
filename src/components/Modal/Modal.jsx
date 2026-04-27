import './Modal.css'

export default function Modal({ thought, onClose, onEdit, onDelete }) {
  if (!thought) return null

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>

        {/* Header */}
        <div className="modal-header">
          {thought.image && (
            <img className="modal-img" src={thought.image} alt="" />
          )}
          <div className="modal-meta">
            <span className="modal-date">{thought.created_at}</span>
            <button className="modal-close" onClick={onClose}>✕</button>
          </div>
        </div>

        {/* Texte — scrollable */}
        <div className="modal-body">
          <p className="modal-text">"{thought.text}"</p>
          {thought.tags?.length > 0 && (
            <div className="modal-tags">
              {thought.tags.map(t => (
                <span key={t} className="modal-tag">#{t}</span>
              ))}
            </div>
          )}
        </div>

        {/* Actions — toujours visibles */}
        <div className="modal-footer">
          <button className="modal-btn modal-btn--edit" onClick={() => onEdit(thought)}>
            ✏️ Modifier
          </button>
          <button className="modal-btn modal-btn--delete" onClick={() => onDelete(thought)}>
            🗑 Supprimer
          </button>
        </div>
      </div>
    </div>
  )
}
