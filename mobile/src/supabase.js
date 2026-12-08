import { createClient } from '@supabase/supabase-js'

// Public project URL and publishable key: safe to ship, every table is protected by RLS.
export const SUPABASE_URL = 'https://cscjcaypqmhbetrzgojb.supabase.co'
export const SUPABASE_KEY = 'sb_publishable_a4awaLwjPBay5Gc0P71pAw_oyXQGPMl'

export const supabase = createClient(SUPABASE_URL, SUPABASE_KEY, {
  auth: { persistSession: true, autoRefreshToken: true, storageKey: 'nova-mobile-auth' },
})

export function safeUrl(value) {
  const text = String(value || '').trim()
  const match = text.match(/https?:\/\/[^\s<>"']+/i)
  const candidate = match ? match[0] : (text.includes('.') && !text.includes(' ') ? 'https://' + text : '')
  try {
    const url = new URL(candidate)
    return ['http:', 'https:'].includes(url.protocol) && url.hostname ? url.toString() : ''
  } catch { return '' }
}

export function roomIdFrom(value) {
  const match = String(value || '').match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i)
  return match ? match[0].toLowerCase() : ''
}

export async function ensureMobileDevice(user) {
  const key = 'nova-mobile-device-' + user.id
  let id = localStorage.getItem(key)
  if (id) {
    const { data } = await supabase.from('nova_devices').select('id').eq('id', id).maybeSingle()
    if (data) { await supabase.from('nova_devices').update({ last_seen: new Date().toISOString() }).eq('id', id); return id }
  }
  const name = /iphone|ipad/i.test(navigator.userAgent) ? 'iPhone' : /android/i.test(navigator.userAgent) ? 'Android' : 'Téléphone'
  const { data, error } = await supabase.from('nova_devices').insert({ name, kind: 'mobile' }).select('id').single()
  if (error) throw error
  localStorage.setItem(key, data.id)
  return data.id
}
