import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Activity, AlertTriangle, ArrowDownRight, ArrowUpRight, CheckCircle2, LayoutDashboard, Network, Plus, Radio, RefreshCw, Search, Server, X } from 'lucide-react'
import './App.css'

type DeviceType = 'router' | 'switch' | 'server'
type Status = 'online' | 'offline'
type Device = { id: number; name: string; ip_address: string; device_type: DeviceType; status: Status }
type DeviceCount = { device_id: number; name: string; device_type: DeviceType; alert_count: number }
type Analytics = {
  total_devices: number; online_devices: number; offline_devices: number; total_alerts: number
  by_type: { device_type: DeviceType; total: number; online: number; offline: number }[]
  by_status: { status: Status; count: number }[]
  alerts_per_device: DeviceCount[]; repeated_alert_devices: DeviceCount[]
  latest_alerts: { id: number; device_id: number; device_name: string; severity: string; message: string; created_at: string }[]
}
async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) throw new Error('Unable to load network data. Check that the API is running.')
  return response.json() as Promise<T>
}
const labels: Record<DeviceType, string> = { router: 'Routers', switch: 'Switches', server: 'Servers' }
const singular: Record<DeviceType, string> = { router: 'Router', switch: 'Switch', server: 'Server' }

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('all')
  const [type, setType] = useState('all')
  const [modal, setModal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [form, setForm] = useState({ name: '', ip_address: '', device_type: 'router' as DeviceType, status: 'online' as Status })
  async function refresh() {
    setError('')
    try {
      const [inventory, data] = await Promise.all([getJson<Device[]>('/devices'), getJson<Analytics>('/analytics/devices')])
      setDevices(inventory); setAnalytics(data)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to load network data.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void refresh() }, [])
  async function addDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setFormError('')
    try {
      const response = await fetch('/devices', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(form) })
      if (!response.ok) {
        const body = await response.json() as { detail?: unknown }
        throw new Error(typeof body.detail === 'string' ? body.detail : 'Please check the device details and try again.')
      }
      setModal(false); setForm({ name: '', ip_address: '', device_type: 'router', status: 'online' }); await refresh()
    } catch (reason) { setFormError(reason instanceof Error ? reason.message : 'Unable to add device.') }
    finally { setSaving(false) }
  }
  const filtered = devices.filter(device => `${device.name} ${device.ip_address}`.toLowerCase().includes(search.toLowerCase()) && (status === 'all' || device.status === status) && (type === 'all' || device.device_type === type))
  const distribution = (['router', 'switch', 'server'] as DeviceType[]).map(deviceType => analytics?.by_type.find(item => item.device_type === deviceType) ?? { device_type: deviceType, total: 0, online: 0, offline: 0 })
  const maxType = Math.max(1, ...distribution.map(item => item.total))
  return <div className="app-shell">
    <aside className="sidebar"><a className="brand" href="#overview"><span className="brand-icon"><Activity size={21}/></span><span>netpulse<span className="brand-period">.</span></span></a><div className="sidebar-label">WORKSPACE</div><a className="nav-item active" href="#overview"><LayoutDashboard size={17}/> Overview</a><a className="nav-item" href="#inventory"><Network size={17}/> Device inventory</a><a className="nav-item" href="#alerts"><AlertTriangle size={17}/> Alert analytics</a><div className="sidebar-bottom"><strong>NetPulse</strong><small>Network operations</small></div></aside>
    <main className="main" id="overview"><header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>Overview</strong></div><div className="topbar-right"><span className="live-dot"/> NETWORK MONITOR <span className="avatar">N</span></div></header><div className="content">
      <div className="page-heading"><div><div className="eyebrow">NETWORK OPERATIONS <span>/</span> OVERVIEW</div><h1>Network overview</h1><p>A clear view of your devices and the alerts that need attention.</p></div><div className="heading-actions"><button className="icon-button" onClick={() => void refresh()} title="Refresh data" aria-label="Refresh data"><RefreshCw size={17}/></button><button className="primary-button" onClick={() => { setFormError(''); setModal(true) }}><Plus size={17}/> Add device</button></div></div>
      {error && <div className="error-banner" role="alert">{error} <button onClick={() => void refresh()}>Retry</button></div>}{loading && <div className="loading">Loading network data...</div>}
      {!loading && analytics && <><div className="section-title"><div><span className="section-index">01</span><h2>At a glance</h2></div><span className="section-note">CURRENT NETWORK STATUS</span></div>
      <div className="stats-grid"><div className="stat"><div className="stat-top"><span>Total devices</span><span className="stat-icon neutral"><Network size={18}/></span></div><div className="stat-value">{analytics.total_devices}</div><div className="stat-foot">Devices in inventory</div></div><div className="stat"><div className="stat-top"><span>Online</span><span className="stat-icon green"><ArrowUpRight size={19}/></span></div><div className="stat-value">{analytics.online_devices}</div><div className="stat-foot"><span className="dot online"/> Operating normally</div></div><div className="stat"><div className="stat-top"><span>Offline</span><span className="stat-icon red"><ArrowDownRight size={19}/></span></div><div className="stat-value">{analytics.offline_devices}</div><div className="stat-foot"><span className="dot offline"/> Requires attention</div></div><div className="stat"><div className="stat-top"><span>Total alerts</span><span className="stat-icon amber"><AlertTriangle size={18}/></span></div><div className="stat-value">{analytics.total_alerts}</div><div className="stat-foot">Recorded events</div></div></div>
      <div className="analytics-grid"><section className="panel distribution"><div className="panel-heading"><div><div className="kicker">DEVICE ANALYTICS</div><h2>Device distribution</h2><p>Online and offline devices by type</p></div><span className="panel-icon"><Activity size={18}/></span></div><div className="legend"><span><i className="legend-online"/> Online</span><span><i className="legend-offline"/> Offline</span></div><div className="bars">{distribution.map(item => <div className="bar-row" key={item.device_type}><div className="bar-label"><span>{labels[item.device_type]}</span><strong>{item.total}</strong></div><div className="bar-track"><span className="bar-online" style={{ width: `${item.online / maxType * 100}%` }}/><span className="bar-offline" style={{ width: `${item.offline / maxType * 100}%` }}/></div><div className="bar-detail">{item.online} online <span>/</span> {item.offline} offline</div></div>)}</div><div className="panel-footer"><span>Inventory breakdown</span><span>BY DEVICE TYPE</span></div></section>
      <section className="panel alert-summary" id="alerts"><div className="panel-heading"><div><div className="kicker">ALERT ANALYTICS</div><h2>Alert activity</h2><p>Events across your network</p></div><span className="panel-icon amber"><AlertTriangle size={18}/></span></div><div className="alert-count"><span className="alert-count-icon"><Radio size={20}/></span><div><strong>{analytics.total_alerts}</strong><span>Total recorded alerts</span></div></div><div className="repeat-heading"><div><strong>Repeated alerts</strong><p>Devices with more than one alert</p></div><span className="count-badge">{analytics.repeated_alert_devices.length} devices</span></div>{analytics.repeated_alert_devices.length ? <div className="repeat-list"><table><thead><tr><th>DEVICE</th><th>TYPE</th><th>ALERTS</th></tr></thead><tbody>{analytics.repeated_alert_devices.map(item => <tr key={item.device_id}><td><strong>{item.name}</strong></td><td>{singular[item.device_type]}</td><td>{item.alert_count}</td></tr>)}</tbody></table></div> : <div className="empty-alert"><CheckCircle2 size={17}/> No repeated alerts</div>}</section></div>
      <section className="latest-section"><div className="section-title"><div><span className="section-index">02</span><h2>Latest alerts</h2></div><span className="section-note">LATEST EVENT PER DEVICE</span></div>{analytics.latest_alerts.length ? <div className="latest-grid">{analytics.latest_alerts.map(alert => <article className="latest-item" key={alert.id}><div className="latest-top"><span className={`severity ${alert.severity === 'critical' ? 'critical' : ''}`}>{alert.severity}</span><time>{new Date(alert.created_at).toLocaleString()}</time></div><strong>{alert.device_name}</strong><p>{alert.message}</p></article>)}</div> : <div className="empty-wide"><CheckCircle2 size={19}/><span>No alerts recorded yet.</span></div>}</section>
      <section className="inventory" id="inventory"><div className="section-title"><div><span className="section-index">03</span><h2>Device inventory</h2><span className="inventory-count">{devices.length}</span></div><span className="section-note">ALL REGISTERED DEVICES</span></div><div className="table-panel"><div className="filters"><label className="search"><Search size={17}/><input aria-label="Search devices" placeholder="Search name or IP address" value={search} onChange={event => setSearch(event.target.value)}/></label><select aria-label="Filter by status" value={status} onChange={event => setStatus(event.target.value)}><option value="all">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select><select aria-label="Filter by type" value={type} onChange={event => setType(event.target.value)}><option value="all">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select><button className="clear-button" onClick={() => { setSearch(''); setStatus('all'); setType('all') }}>Clear filters</button></div><div className="table-scroll"><table><thead><tr><th>DEVICE NAME</th><th>IP ADDRESS</th><th>TYPE</th><th>STATUS</th><th>ALERTS</th></tr></thead><tbody>{filtered.map(device => <tr key={device.id}><td><span className="device-name"><span className="device-icon"><Server size={15}/></span>{device.name}</span></td><td className="mono">{device.ip_address}</td><td>{singular[device.device_type]}</td><td><span className={`status ${device.status}`}><i className={`dot ${device.status}`}/>{device.status}</span></td><td>{analytics.alerts_per_device.find(item => item.device_id === device.id)?.alert_count ?? 0}</td></tr>)}</tbody></table></div>{!filtered.length && <div className="table-empty">{devices.length ? 'No devices match your filters.' : 'No devices registered yet.'}</div>}<div className="table-footer">Showing {filtered.length} of {devices.length} devices <span>NETPULSE INVENTORY</span></div></div></section><footer><span>NETPULSE <b>/</b> NETWORK OPERATIONS</span><span>Built for a clearer network.</span></footer></>}
    </div></main>
    {modal && <div className="modal-backdrop" onClick={() => setModal(false)}><div className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title" onClick={event => event.stopPropagation()}><div className="modal-heading"><div><div className="kicker">INVENTORY</div><h2 id="modal-title">Add device</h2></div><button className="icon-button" aria-label="Close" title="Close" onClick={() => setModal(false)}><X size={18}/></button></div><form onSubmit={event => void addDevice(event)}><label>Device name<input required maxLength={100} placeholder="e.g. RTR-101" value={form.name} onChange={event => setForm({ ...form, name: event.target.value })}/></label><label>IP address<input required placeholder="e.g. 192.168.1.1" value={form.ip_address} onChange={event => setForm({ ...form, ip_address: event.target.value })}/></label><label>Device type<select value={form.device_type} onChange={event => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label><label>Status<select value={form.status} onChange={event => setForm({ ...form, status: event.target.value as Status })}><option value="online">Online</option><option value="offline">Offline</option></select></label>{formError && <p className="form-error" role="alert">{formError}</p>}<div className="modal-actions"><button type="button" className="secondary-button" onClick={() => setModal(false)}>Cancel</button><button className="primary-button" disabled={saving}>{saving ? 'Adding...' : 'Add device'}</button></div></form></div></div>}
  </div>
}
export default App