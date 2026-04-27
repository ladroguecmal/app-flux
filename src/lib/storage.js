import { supabase } from './supabase.js'

const LOCAL_KEY = 'pensees_v4'

// ═══════════════════════════════════════════
// LOCAL — toujours disponible, offline-first
// ═══════════════════════════════════════════

export function localGet() {
  try {
    const raw = localStorage.getItem(LOCAL_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function localSet(thoughts) {
  localStorage.setItem(LOCAL_KEY, JSON.stringify(thoughts))
}

// ═══════════════════════════════════════════
// CLOUD — Supabase, si connecté
// ═══════════════════════════════════════════

export async function cloudFetch(userId) {
  const { data, error } = await supabase
    .from('thoughts')
    .select('*')
    .eq('user_id', userId)
    .order('created_at', { ascending: false })

  if (error) throw error
  return data
}

export async function cloudInsert(thought, userId) {
  const { data, error } = await supabase
    .from('thoughts')
    .insert([{ ...thought, user_id: userId }])
    .select()
    .single()

  if (error) throw error
  return data
}

export async function cloudUpdate(id, updates, userId) {
  const { data, error } = await supabase
    .from('thoughts')
    .update(updates)
    .eq('id', id)
    .eq('user_id', userId)
    .select()
    .single()

  if (error) throw error
  return data
}

export async function cloudDelete(id, userId) {
  const { error } = await supabase
    .from('thoughts')
    .delete()
    .eq('id', id)
    .eq('user_id', userId)

  if (error) throw error
}

// ═══════════════════════════════════════════
// IMAGE — stockage Supabase Storage
// ═══════════════════════════════════════════

export async function uploadImage(file, userId) {
  const ext = file.name.split('.').pop()
  const path = `${userId}/${Date.now()}.${ext}`

  const { error } = await supabase.storage
    .from('thought-images')
    .upload(path, file, { cacheControl: '3600', upsert: false })

  if (error) throw error

  const { data } = supabase.storage
    .from('thought-images')
    .getPublicUrl(path)

  return data.publicUrl
}

export async function deleteImage(url) {
  // Extraire le path depuis l'URL publique
  const path = url.split('/thought-images/')[1]
  if (!path) return
  await supabase.storage.from('thought-images').remove([path])
}

// ═══════════════════════════════════════════
// DRAFT — brouillon en cours
// ═══════════════════════════════════════════

export function draftGet() {
  try {
    const raw = localStorage.getItem('pensees_draft_v4')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function draftSet(draft) {
  if (draft && (draft.text || draft.audioBlob)) {
    localStorage.setItem('pensees_draft_v4', JSON.stringify(draft))
  } else {
    localStorage.removeItem('pensees_draft_v4')
  }
}

export function draftClear() {
  localStorage.removeItem('pensees_draft_v4')
}

// ═══════════════════════════════════════════
// PRESETS TAGS
// ═══════════════════════════════════════════

const DEFAULTS_TAGS = [
  'philosophie','motivation','sagesse','projet',
  'créativité','quotidien','idée','personnel'
]

export function tagsGet() {
  try {
    const raw = localStorage.getItem('pensees_tags_v4')
    return raw ? JSON.parse(raw) : [...DEFAULTS_TAGS]
  } catch {
    return [...DEFAULTS_TAGS]
  }
}

export function tagsSet(tags) {
  localStorage.setItem('pensees_tags_v4', JSON.stringify(tags))
}
