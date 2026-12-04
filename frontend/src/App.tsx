import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  ApiError,
  createDevice,
  fetchAnalytics,
  fetchDevices,
  fetchMe,
  login,
  tokenStore,
} from './api'
import type { Analytics, Device, DeviceInput } from './api'
import './App.css'

const PAGE_SIZE = 10

function errorMessage(err: unknown): string {
  if (err instanceof ApiError) return err.message
  return 'Something went wrong. Is the API running on port 8000?'
}

function LoginPanel({ onLoggedIn }: { onLoggedIn: (role: string) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      tokenStore.set(await login(username, password))
      const me = await fetchMe()
      onLoggedIn(me.role)
    } catch (err) {
      tokenStore.clear()
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card login" onSubmit={handleSubmit}>
      <h2>Sign in to NetPulse</h2>
      <label>
        Username
        <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
      </label>
      <label>
        Password
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <button type="submit" disabled={busy}>{busy ? 'Signing in...' : 'Sign in'}</button>
    </form>
  )
}

interface Filters {
  search: string
  status: string
  device_type: string
}

function DeviceFilters({ filters, onChange }: { filters: Filters; onChange: (next: Filters) => void }) {
  return (
    <div className="filters">
      <input
        placeholder="Search name, ID, IP, location"
        aria-label="Search devices"
        value={filters.search}
        onChange={(e) => onChange({ ...filters, search: e.target.value })}
      />
      <select aria-label="Filter by status" value={filters.status} onChange={(e) => onChange({ ...filters, status: e.target.value })}>
        <option value="">All statuses</option>
        <option value="online">Online</option>
        <option value="offline">Offline</option>
      </select>
      <select aria-label="Filter by type" value={filters.device_type} onChange={(e) => onChange({ ...filters, device_type: e.target.value })}>
        <option value="">All types</option>
        <option value="router">Router</option>
        <option value="switch">Switch</option>
        <option value="server">Server</option>
      </select>
    </div>
  )
}

function DeviceTable({ refreshKey, filters }: { refreshKey: number; filters: Filters }) {
  const [devices, setDevices] = useState<Device[]>([])
  const [offset, setOffset] = useState(0)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    fetchDevices({
      search: filters.search || undefined,
      status: filters.status || undefined,
      device_type: filters.device_type || undefined,
      limit: PAGE_SIZE,
      offset,
    })
      .then((rows) => {
        if (!cancelled) setDevices(rows)
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(errorMessage(err))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [filters, offset, refreshKey])

  return (
    <div className="card">
      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="muted">Loading devices...</p>}
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Type</th>
            <th>IP address</th>
            <th>Status</th>
            <th>Location</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((d) => (
            <tr key={d.id}>
              <td>{d.device_id}</td>
              <td>{d.device_name}</td>
              <td>{d.device_type}</td>
              <td>{d.ip_address}</td>
              <td><span className={`badge ${d.status}`}>{d.status}</span></td>
              <td>{d.location}</td>
            </tr>
          ))}
          {!loading && devices.length === 0 && !error && (
            <tr>
              <td colSpan={6} className="muted">No devices match these filters.</td>
            </tr>
          )}
        </tbody>
      </table>
      <div className="pager">
        <button type="button" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>
          Previous
        </button>
        <span>Page {Math.floor(offset / PAGE_SIZE) + 1}</span>
        <button type="button" disabled={devices.length < PAGE_SIZE || loading} onClick={() => setOffset(offset + PAGE_SIZE)}>
          Next
        </button>
      </div>
    </div>
  )
}

const EMPTY_DEVICE: DeviceInput = {
  device_id: '',
  device_name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
  location: '',
}

function AddDeviceForm({ onCreated }: { onCreated: () => void }) {
  const [form, setForm] = useState<DeviceInput>(EMPTY_DEVICE)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      const created = await createDevice(form)
      setMessage(`Added ${created.device_name}.`)
      setForm(EMPTY_DEVICE)
      onCreated()
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  const set = (key: keyof DeviceInput) => (e: { target: { value: string } }) =>
    setForm({ ...form, [key]: e.target.value })

  return (
    <form className="card add-device" onSubmit={handleSubmit}>
      <h2>Add device</h2>
      <div className="grid">
        <label>ID<input value={form.device_id} onChange={set('device_id')} maxLength={20} required /></label>
        <label>Name<input value={form.device_name} onChange={set('device_name')} maxLength={100} required /></label>
        <label>
          Type
          <select value={form.device_type} onChange={set('device_type')}>
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>
        </label>
        <label>IP address<input value={form.ip_address} onChange={set('ip_address')} minLength={7} maxLength={45} required /></label>
        <label>
          Status
          <select value={form.status} onChange={set('status')}>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
          </select>
        </label>
        <label>Location<input value={form.location} onChange={set('location')} maxLength={100} /></label>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {message && <p className="success" role="status">{message}</p>}
      <button type="submit">Add device</button>
    </form>
  )
}

function AnalyticsPanel({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<Analytics | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchAnalytics().then(setData).catch((err: unknown) => setError(errorMessage(err)))
  }, [refreshKey])

  if (error) return <div className="card"><p className="error" role="alert">{error}</p></div>
  if (!data) return <div className="card"><p className="muted">Loading analytics...</p></div>

  const total = data.by_type.reduce((sum, row) => sum + row.count, 0)
  const offline = data.by_status.find((row) => row.status === 'offline')?.count ?? 0
  return (
    <div className="stats">
      <div className="card stat"><span>{total}</span>Devices</div>
      <div className="card stat"><span>{total - offline}</span>Online</div>
      <div className="card stat"><span>{offline}</span>Offline</div>
      <div className="card stat"><span>{data.devices_with_alerts.length}</span>With alerts</div>
    </div>
  )
}

export default function App() {
  const [role, setRole] = useState<string | null>(null)
  const [checking, setChecking] = useState(true)
  const [refreshKey, setRefreshKey] = useState(0)
  const [filters, setFilters] = useState<Filters>({ search: '', status: '', device_type: '' })

  const restoreSession = useCallback(async () => {
    if (!tokenStore.get()) {
      setChecking(false)
      return
    }
    try {
      const me = await fetchMe()
      setRole(me.role)
    } catch {
      tokenStore.clear()
    } finally {
      setChecking(false)
    }
  }, [])

  useEffect(() => {
    restoreSession()
  }, [restoreSession])

  function signOut() {
    tokenStore.clear()
    setRole(null)
  }

  if (checking) return <main className="app"><p className="muted">Loading...</p></main>

  if (!role) {
    return (
      <main className="app narrow">
        <h1>NetPulse</h1>
        <LoginPanel onLoggedIn={setRole} />
      </main>
    )
  }

  return (
    <main className="app">
      <header>
        <h1>NetPulse</h1>
        <div className="session">
          <span className="muted">Signed in as {role}</span>
          <button type="button" className="secondary" onClick={signOut}>Sign out</button>
        </div>
      </header>
      <AnalyticsPanel refreshKey={refreshKey} />
      <DeviceFilters filters={filters} onChange={setFilters} />
      <DeviceTable key={JSON.stringify(filters)} refreshKey={refreshKey} filters={filters} />
      {role === 'admin' ? (
        <AddDeviceForm onCreated={() => setRefreshKey((k) => k + 1)} />
      ) : (
        <p className="muted">Viewer accounts can browse devices. Only admins can add devices.</p>
      )}
    </main>
  )
}
