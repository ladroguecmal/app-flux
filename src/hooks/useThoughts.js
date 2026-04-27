import { useState, useEffect, useCallback } from 'react'
import {
  localGet, localSet,
  cloudFetch, cloudInsert, cloudUpdate, cloudDelete,
  uploadImage
} from '../lib/storage.js'

const DEFAULTS = [
  { id: 1, text: "L'intelligence n'est pas la capacité de stocker des informations, mais de savoir où les trouver.", tags: ['philosophie'], image: null, type: 'text', created_at: '2026-04-20' },
  { id: 2, text: "Chaque matin est une page blanche.", tags: ['motivation'], image: null, type: 'text', created_at: '2026-04-21' },
  { id: 3, text: "Le silence est parfois la réponse la plus éloquente.", tags: ['sagesse'], image: null, type: 'text', created_at: '2026-04-22' },
  { id: 4, text: "Réduire la friction entre la pensée et sa capture — c'est ça l'objectif.", tags: ['projet'], image: null, type: 'text', created_at: '2026-04-23' },
  { id: 5, text: "La créativité, c'est relier des points que personne d'autre ne voit.", tags: ['créativité'], image: null, type: 'text', created_at: '2026-04-23' },
  { id: 6, text: "Respirer, observer, puis agir.", tags: ['sagesse'], image: null, type: 'text', created_at: '2026-04-24' },
]

export function useThoughts(user) {
  const [thoughts, setThoughts] = useState([])
  const [loading, setLoading]   = useState(true)
  const [synced, setSynced]     = useState(false)

  // ── Chargement initial ──
  useEffect(() => {
    const local = localGet()
    setThoughts(local.length ? local : DEFAULTS)
    setLoading(false)

    // Si connecté → sync cloud
    if (user) syncFromCloud(user.id)
  }, [user])

  const syncFromCloud = async (userId) => {
    try {
      const remote = await cloudFetch(userId)
      if (remote.length) {
        setThoughts(remote)
        localSet(remote)
      }
      setSynced(true)
    } catch (e) {
      console.warn('Cloud sync failed, using local data', e)
    }
  }

  // ── Ajouter ──
  const addThought = useCallback(async ({ text, tags, imageFile, type = 'text' }) => {
    let image = null

    // Upload image si fournie et connecté
    if (imageFile && user) {
      try { image = await uploadImage(imageFile, user.id) }
      catch (e) { console.warn('Image upload failed', e) }
    } else if (imageFile) {
      // Fallback base64 local si offline
      image = await fileToBase64(imageFile)
    }

    const base = {
      text: text.trim(),
      tags: tags || [],
      image,
      type,
      created_at: new Date().toISOString().slice(0, 10),
    }

    if (user) {
      try {
        const saved = await cloudInsert(base, user.id)
        setThoughts(prev => {
          const next = [saved, ...prev]
          localSet(next)
          return next
        })
        return saved
      } catch (e) {
        console.warn('Cloud insert failed, saving local', e)
      }
    }

    // Local fallback
    const local = { ...base, id: Date.now() }
    setThoughts(prev => {
      const next = [local, ...prev]
      localSet(next)
      return next
    })
    return local
  }, [user])

  // ── Modifier ──
  const updateThought = useCallback(async (id, updates) => {
    if (user) {
      try {
        const saved = await cloudUpdate(id, updates, user.id)
        setThoughts(prev => {
          const next = prev.map(t => t.id === id ? saved : t)
          localSet(next)
          return next
        })
        return
      } catch (e) {
        console.warn('Cloud update failed', e)
      }
    }

    setThoughts(prev => {
      const next = prev.map(t => t.id === id ? { ...t, ...updates } : t)
      localSet(next)
      return next
    })
  }, [user])

  // ── Supprimer ──
  const deleteThought = useCallback(async (id) => {
    if (user) {
      try { await cloudDelete(id, user.id) }
      catch (e) { console.warn('Cloud delete failed', e) }
    }

    setThoughts(prev => {
      const next = prev.filter(t => t.id !== id)
      localSet(next)
      return next
    })
  }, [user])

  // ── Export ──
  const exportTxt = useCallback(() => {
    const txt = thoughts
      .map((t, i) => `[${i + 1}] ${t.created_at}\n${t.text}\nTags: ${t.tags.join(', ')}\n`)
      .join('\n---\n\n')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([txt], { type: 'text/plain' }))
    a.download = `pensees_${new Date().toISOString().slice(0, 10)}.txt`
    a.click()
  }, [thoughts])

  return { thoughts, loading, synced, addThought, updateThought, deleteThought, exportTxt }
}

// ── Helpers ──
function fileToBase64(file) {
  return new Promise((res, rej) => {
    const r = new FileReader()
    r.onload = e => res(e.target.result)
    r.onerror = rej
    r.readAsDataURL(file)
  })
}
