import React, { useEffect, useMemo, useRef, useState } from 'react'
import { supabase, safeUrl, roomIdFrom, ensureMobileDevice } from './supabase.js'

const YORU = 'https://yoru.sellup.workers.dev/'
const Icon = ({ d, size = 22 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" dangerouslySetInnerHTML={{ __html: d }} />
)
const ICONS = {
  send: '<path d="M4 12 20 4l-6 16-3-7-7-1Z"/>',
  tabs: '<rect x="3.5" y="7" width="13" height="12.5" rx="2.5"/><path d="M7.5 4.5h10.5A2.5 2.5 0 0 1 20.5 7v10"/>',
  live: '<circle cx="12" cy="12" r="3"/><path d="M6.3 6.3a8 8 0 0 0 0 11.4M17.7 6.3a8 8 0 0 1 0 11.4"/>',
  video: '<rect x="3.8" y="6" width="16.4" height="12" rx="3"/><path d="M10.4 9.6v4.8l4-2.4Z"/>',
  out: '<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>',
  pc: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  search: '<circle cx="10.8" cy="10.8" r="6.3"/><path d="m15.5 15.5 4.5 4.5"/>',
}

function Logo() {
  return (
    <svg viewBox="0 0 200 120" width="58" height="35" aria-hidden="true">
      <defs><linearGradient id="n" x2=".8" y2="1"><stop stopColor="#bd57ff" /><stop offset=".5" stopColor="#8d17ff" /><stop offset="1" stopColor="#6500ed" /></linearGradient></defs>
      <path fill="url(#n)" d="M4 108C21 77 44 13 72 9c32-5 36 60 49 58 14-3 47-54 75-60-24 39-48 100-79 101-31 1-31-60-44-61C59 46 36 91 4 108Z" />
    </svg>
  )
}

function Login() {
  const [mode, setMode] = useState('in')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e) {
    e.preventDefault(); setBusy(true); setMessage('')
    const { error } = mode === 'in'
      ? await supabase.auth.signInWithPassword({ email, password })
      : await supabase.auth.signUp({ email, password, options: { data: { app: 'nova', display_name: email.split('@')[0] }, emailRedirectTo: location.origin } })
    setBusy(false)
    if (error) setMessage(error.message.includes('Invalid login') ? 'E-mail ou mot de passe incorrect.' : error.message)
    else if (mode === 'up') setMessage('Compte créé. Confirmez votre e-mail si un message vous est envoyé, puis connectez-vous.')
  }
  return (
    <main className="center">
      <div className="card login">
        <Logo />
        <h1>Nova</h1>
        <p className="muted">Le compagnon mobile de votre navigateur. Utilisez le même compte que dans Nova sur PC.</p>
        <form onSubmit={submit}>
          <input type="email" required autoComplete="email" placeholder="E-mail" value={email} onChange={(e) => setEmail(e.target.value)} />
          <input type="password" required minLength={8} autoComplete={mode === 'in' ? 'current-password' : 'new-password'} placeholder="Mot de passe (8 caractères min.)" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button className="primary" disabled={busy}>{busy ? '…' : mode === 'in' ? 'Se connecter' : 'Créer le compte'}</button>
        </form>
        {message && <p className="note">{message}</p>}
        <button className="link" onClick={() => setMode(mode === 'in' ? 'up' : 'in')}>{mode === 'in' ? 'Pas de compte ? Créer un compte' : 'Déjà un compte ? Se connecter'}</button>
      </div>
    </main>
  )
}

const ENGINES = { Google: 'https://www.google.com/search?q=', DuckDuckGo: 'https://duckduckgo.com/?q=', Bing: 'https://www.bing.com/search?q=' }
const SHORTCUTS = [['YouTube', 'https://m.youtube.com/'], ['Google', 'https://www.google.com/'], ['Twitch', 'https://m.twitch.tv/'], ['Netflix', 'https://www.netflix.com/'], ['Discord', 'https://discord.com/app'], ['Wikipédia', 'https://fr.wikipedia.org/'], ['Yoru', YORU], ['Claude', 'https://claude.ai/']]

function SearchView({ devices }) {
  const [query, setQuery] = useState('')
  const [engine, setEngine] = useState(() => localStorage.getItem('nova-engine') || 'Google')
  const recent = (() => { try { return JSON.parse(localStorage.getItem('nova-recent') || '[]') } catch { return [] } })()
  const pcTabs = devices.filter((d) => d.kind === 'pc').flatMap((d) => d.tabs || []).slice(0, 6)
  function go(value) {
    const text = value.trim(); if (!text) return
    const direct = /^(https?:\/\/)?[\w-]+(\.[\w-]+)+(\/\S*)?$/i.test(text) ? safeUrl(text) : ''
    const url = direct || ENGINES[engine] + encodeURIComponent(text)
    localStorage.setItem('nova-recent', JSON.stringify([text, ...recent.filter((r) => r !== text)].slice(0, 8)))
    window.open(url, '_blank', 'noopener')
  }
  return (
    <section className="search">
      <div className="hero"><Logo /><h1>Nova</h1></div>
      <form className="searchbar" onSubmit={(e) => { e.preventDefault(); go(query) }}>
        <Icon d={ICONS.search} />
        <input type="search" enterKeyHint="go" autoCapitalize="off" autoCorrect="off" placeholder={'Rechercher avec ' + engine + ' ou entrer une adresse'} value={query} onChange={(e) => setQuery(e.target.value)} />
      </form>
      <div className="engines">{Object.keys(ENGINES).map((name) => (
        <button key={name} className={engine === name ? 'chip active' : 'chip'} onClick={() => { setEngine(name); localStorage.setItem('nova-engine', name) }}>{name}</button>
      ))}</div>
      {recent.length > 0 && <div className="recent">{recent.map((r) => <button key={r} className="chip" onClick={() => go(r)}>{r}</button>)}</div>}
      <h2>Favoris</h2>
      <div className="grid">{SHORTCUTS.map(([name, url]) => {
        const host = new URL(url).hostname
        return <a key={name} className="tile" href={url} target="_blank" rel="noopener noreferrer"><span><img alt="" src={`https://${host}/favicon.ico`} onError={(e) => { e.currentTarget.replaceWith(Object.assign(document.createElement('b'), { textContent: name[0] })) }} /></span>{name}</a>
      })}</div>
      {pcTabs.length > 0 && (<>
        <h2>Ouvert sur votre PC</h2>
        <div className="card"><ul className="tabs">{pcTabs.map((t, i) => { let host = ''; try { host = new URL(t.url).hostname } catch { /* */ } return (
          <li key={i}><a href={t.url} target="_blank" rel="noopener noreferrer"><img alt="" src={`https://${host}/favicon.ico`} onError={(e) => { e.currentTarget.style.visibility = 'hidden' }} /><span><b>{t.title || host}</b><small>{host}</small></span><Icon d={ICONS.out} size={16} /></a></li>) })}</ul></div>
      </>)}
    </section>
  )
}

function SendView({ deviceId, devices, initial }) {
  const pcs = devices.filter((d) => d.kind === 'pc')
  const [value, setValue] = useState(initial || '')
  const [target, setTarget] = useState('')
  const [status, setStatus] = useState('')
  useEffect(() => { if (initial) setValue(initial) }, [initial])
  async function send(e) {
    e?.preventDefault()
    const url = safeUrl(value)
    if (!url) { setStatus('Entrez une adresse web valide.'); return }
    const { error } = await supabase.from('nova_sent_links').insert({ url, title: null, target_device: target || null, from_device: deviceId })
    setStatus(error ? 'Envoi impossible : ' + error.message : 'Envoyé ! La page s’ouvre dans Nova sur votre PC.')
    if (!error) setValue('')
  }
  async function paste() {
    try { setValue(await navigator.clipboard.readText()) } catch { setStatus('Autorisez le presse-papiers ou collez manuellement.') }
  }
  return (
    <section>
      <h2>Envoyer au PC</h2>
      <p className="muted">Le lien s’ouvre dans un nouvel onglet de Nova. Astuce Android : bouton Partager → Nova.</p>
      <form className="card" onSubmit={send}>
        <input inputMode="url" placeholder="https://…" value={value} onChange={(e) => setValue(e.target.value)} />
        <div className="row">
          <select value={target} onChange={(e) => setTarget(e.target.value)}>
            <option value="">Tous mes PC</option>
            {pcs.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <button type="button" className="ghost" onClick={paste}>Coller</button>
        </div>
        <button className="primary"><Icon d={ICONS.send} size={18} /> Envoyer</button>
        {status && <p className="note">{status}</p>}
        {!pcs.length && <p className="note">Aucun PC relié pour l’instant : connectez-vous dans Nova › Paramètres › Compte et démarrage › Nova en ligne.</p>}
      </form>
    </section>
  )
}

function TabsView({ devices, reload }) {
  const pcs = devices.filter((d) => d.kind === 'pc')
  return (
    <section>
      <div className="title-row"><h2>Onglets du PC</h2><button className="ghost small" onClick={reload}>Actualiser</button></div>
      {!pcs.length && <p className="card muted">Aucun PC relié. Connectez Nova sur votre PC avec le même compte.</p>}
      {pcs.map((d) => (
        <div className="card" key={d.id}>
          <div className="device"><Icon d={ICONS.pc} /><div><b>{d.name}</b><span className="muted"> · {d.tabs_updated_at ? 'mis à jour ' + new Date(d.tabs_updated_at).toLocaleString('fr-FR', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : 'jamais synchronisé'}</span></div></div>
          {(d.tabs || []).length === 0 && <p className="muted">Pas d’onglet web ouvert.</p>}
          <ul className="tabs">
            {(d.tabs || []).map((t, i) => {
              let host = ''; try { host = new URL(t.url).hostname } catch { /* ignore */ }
              return (
                <li key={i}><a href={t.url} target="_blank" rel="noopener noreferrer">
                  <img alt="" src={`https://${host}/favicon.ico`} onError={(e) => { e.currentTarget.style.visibility = 'hidden' }} />
                  <span><b>{t.title || host}</b><small>{host}</small></span><Icon d={ICONS.out} size={16} />
                </a></li>
              )
            })}
          </ul>
        </div>
      ))}
    </section>
  )
}

function LiveView({ initialRoom }) {
  const [input, setInput] = useState(initialRoom || '')
  const [room, setRoom] = useState(roomIdFrom(initialRoom))
  const [page, setPage] = useState(null)
  const [auto, setAuto] = useState(false)
  const [status, setStatus] = useState('')
  const autoRef = useRef(auto); autoRef.current = auto
  useEffect(() => {
    if (!room) return
    let alive = true
    setStatus('Connexion…')
    supabase.rpc('nova_room_state', { room_id: room }).then(({ data }) => {
      if (!alive) return
      if (data && data[0]) { setPage(data[0]); setStatus('En direct') } else setStatus('Salon introuvable ou terminé.')
    })
    const channel = supabase.channel('nova-room-' + room)
      .on('broadcast', { event: 'page' }, ({ payload }) => {
        const url = safeUrl(payload?.url)
        if (!url) return
        setPage({ url, title: String(payload.title || '').slice(0, 300), updated_at: new Date().toISOString() }); setStatus('En direct')
        if (autoRef.current) window.open(url, '_blank', 'noopener')
      })
      .on('broadcast', { event: 'end' }, () => setStatus('L’hôte a terminé la co-navigation.'))
      .subscribe()
    return () => { alive = false; supabase.removeChannel(channel) }
  }, [room])
  return (
    <section>
      <h2>Co-navigation</h2>
      <p className="muted">Suivez en direct la page d’un ami (ou de votre PC). L’hôte lance la co-navigation dans Nova et partage le lien.</p>
      <form className="card" onSubmit={(e) => { e.preventDefault(); const id = roomIdFrom(input); setRoom(id); if (!id) setStatus('Lien de salon invalide.') }}>
        <input placeholder="Lien ou code du salon" value={input} onChange={(e) => setInput(e.target.value)} />
        <button className="primary"><Icon d={ICONS.live} size={18} /> Rejoindre</button>
      </form>
      {room && (
        <div className="card live">
          <p className="status"><span className={status === 'En direct' ? 'dot on' : 'dot'} />{status}</p>
          {page?.url && (<>
            <b className="page-title">{page.title || page.url}</b>
            <small className="muted">{page.url}</small>
            <a className="primary" href={page.url} target="_blank" rel="noopener noreferrer"><Icon d={ICONS.out} size={18} /> Ouvrir la page</a>
          </>)}
          <label className="toggle"><input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> Ouvrir automatiquement chaque nouvelle page</label>
        </div>
      )}
      <h2>Yoru</h2>
      <div className="card">
        <p className="muted">Regardez une vidéo ensemble. Collez un lien de soirée Yoru ou ouvrez Yoru.</p>
        <YoruJoin />
      </div>
    </section>
  )
}

function YoruJoin() {
  const [link, setLink] = useState('')
  const valid = useMemo(() => { try { const u = new URL(link); return u.origin === new URL(YORU).origin && /room=[0-9a-f-]{36}/i.test(u.search) } catch { return false } }, [link])
  return (
    <>
      <input placeholder="Lien de soirée Yoru" value={link} onChange={(e) => setLink(e.target.value)} />
      <div className="row">
        <a className={valid ? 'primary' : 'primary disabled'} href={valid ? link : undefined} target="_blank" rel="noopener noreferrer"><Icon d={ICONS.video} size={18} /> Rejoindre la soirée</a>
        <a className="ghost" href={YORU} target="_blank" rel="noopener noreferrer">Ouvrir Yoru</a>
      </div>
    </>
  )
}

export default function App() {
  const [session, setSession] = useState(null)
  const [ready, setReady] = useState(false)
  const [devices, setDevices] = useState([])
  const [deviceId, setDeviceId] = useState('')
  const params = new URLSearchParams(location.search)
  const shared = location.pathname === '/share' ? safeUrl([params.get('url'), params.get('text'), params.get('title')].filter(Boolean).join(' ')) : ''
  const roomParam = location.pathname.startsWith('/room/') ? location.pathname.split('/')[2] : params.get('room') || ''
  const [tab, setTab] = useState(roomParam ? 'live' : shared ? 'send' : 'search')

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => { setSession(data.session); setReady(true) })
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setSession(s))
    return () => data.subscription.unsubscribe()
  }, [])
  async function loadDevices() {
    const { data } = await supabase.from('nova_devices').select('id,name,kind,tabs,tabs_updated_at,last_seen').order('last_seen', { ascending: false })
    setDevices(data || [])
  }
  useEffect(() => {
    if (!session) return
    ensureMobileDevice(session.user).then(setDeviceId).catch(() => {})
    loadDevices()
    const timer = setInterval(loadDevices, 20000)
    return () => clearInterval(timer)
  }, [session])

  if (!ready) return <main className="center"><Logo /></main>
  if (!session && tab !== 'live' && tab !== 'search') return <Login />
  return (
    <div className="app">
      <header>
        <Logo />
        <span className="brand">Nova</span>
        {session ? <button className="ghost small" onClick={() => supabase.auth.signOut()}>Déconnexion</button> : <button className="ghost small" onClick={() => setTab('send')}>Se connecter</button>}
      </header>
      <main>
        {tab === 'search' && <SearchView devices={devices} />}
        {tab === 'send' && (session ? <SendView deviceId={deviceId} devices={devices} initial={shared} /> : <Login />)}
        {tab === 'tabs' && (session ? <TabsView devices={devices} reload={loadDevices} /> : <Login />)}
        {tab === 'live' && <LiveView initialRoom={roomParam} />}
      </main>
      <nav>
        {[['search', 'Rechercher', ICONS.search], ['send', 'Envoyer', ICONS.send], ['tabs', 'Onglets', ICONS.tabs], ['live', 'En direct', ICONS.live]].map(([key, label, d]) => (
          <button key={key} className={tab === key ? 'active' : ''} onClick={() => setTab(key)}><Icon d={d} /><span>{label}</span></button>
        ))}
      </nav>
    </div>
  )
}
