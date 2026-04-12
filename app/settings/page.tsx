'use client'
import { useEffect, useState } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Sidebar } from '@/components/Sidebar'

export default function SettingsPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [config, setConfig] = useState<Record<string, unknown> | null>(null)
  const [saving, setSaving] = useState(false)
  const [scanning, setScanning] = useState(false)
  const [msg, setMsg] = useState('')

  // API key inputs
  const [anthropicKey, setAnthropicKey] = useState('')
  const [openaiKey, setOpenaiKey] = useState('')

  // Alert thresholds
  const [lowCredits, setLowCredits] = useState('20')
  const [highDaily, setHighDaily] = useState('10')
  const [renewalDays, setRenewalDays] = useState('7')

  useEffect(() => {
    if (status === 'unauthenticated') router.push('/login')
    if (status === 'authenticated' && session.role !== 'admin') router.push('/')
  }, [status, session, router])

  useEffect(() => {
    if (status === 'authenticated') {
      fetch('/api/settings')
        .then(r => r.json())
        .then(data => {
          setConfig(data)
          const thresholds = data.alertThresholds || []
          setLowCredits(thresholds.find((t: Record<string, unknown>) => t.type === 'low_credits')?.value?.toString() || '20')
          setHighDaily(thresholds.find((t: Record<string, unknown>) => t.type === 'high_daily_spend')?.value?.toString() || '10')
          setRenewalDays(thresholds.find((t: Record<string, unknown>) => t.type === 'renewal_upcoming')?.value?.toString() || '7')
        })
    }
  }, [status])

  const save = async () => {
    setSaving(true)
    setMsg('')
    try {
      const current = config || {}
      const currentKeys = (current.apiKeys as Array<Record<string, string>>) || []

      const apiKeys = [...currentKeys]
      if (anthropicKey && !anthropicKey.includes('••')) {
        const idx = apiKeys.findIndex(k => k.service === 'anthropic')
        const entry = { service: 'anthropic', key: anthropicKey, addedAt: new Date().toISOString() }
        idx >= 0 ? apiKeys.splice(idx, 1, entry) : apiKeys.push(entry)
      }
      if (openaiKey && !openaiKey.includes('••')) {
        const idx = apiKeys.findIndex(k => k.service === 'openai')
        const entry = { service: 'openai', key: openaiKey, addedAt: new Date().toISOString() }
        idx >= 0 ? apiKeys.splice(idx, 1, entry) : apiKeys.push(entry)
      }

      const alertThresholds = [
        { type: 'low_credits', value: parseFloat(lowCredits), enabled: true },
        { type: 'high_daily_spend', value: parseFloat(highDaily), enabled: true },
        { type: 'renewal_upcoming', value: parseInt(renewalDays), enabled: true },
      ]

      await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ apiKeys, alertThresholds }),
      })
      setMsg('Saved.')
      setAnthropicKey('')
      setOpenaiKey('')
    } finally {
      setSaving(false)
    }
  }

  const runScan = async () => {
    setScanning(true)
    setMsg('')
    try {
      const res = await fetch('/api/scan')
      const data = await res.json()
      setMsg(`Scan complete — ${data.count} subscriptions found.`)
    } finally {
      setScanning(false)
    }
  }

  if (status === 'loading' || !config) return null

  const gmailAccounts = (config.gmailAccounts as Array<Record<string, string>>) || []

  return (
    <div className="shell">
      <Sidebar />
      <main className="main">
        <div className="page-header">
          <div>
            <div className="page-title">Admin</div>
            <h1 className="page-heading">Settings</h1>
          </div>
        </div>

        {msg && (
          <div className="alert-banner alert-banner-warn" style={{ marginBottom: 20 }}>
            {msg}
          </div>
        )}

        {/* API Keys */}
        <div className="panel" style={{ marginBottom: 20 }}>
          <div className="panel-header">
            <span className="panel-title">API Keys</span>
          </div>
          <div className="panel-body" style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            <div>
              <label className="field-label">Anthropic API Key</label>
              <input
                type="password"
                placeholder={gmailAccounts.length > 0 ? 'sk-ant-•••• (saved)' : 'sk-ant-...'}
                value={anthropicKey}
                onChange={e => setAnthropicKey(e.target.value)}
              />
            </div>
            <div>
              <label className="field-label">OpenAI API Key</label>
              <input
                type="password"
                placeholder="sk-proj-..."
                value={openaiKey}
                onChange={e => setOpenaiKey(e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Gmail Accounts */}
        <div className="panel" style={{ marginBottom: 20 }}>
          <div className="panel-header">
            <span className="panel-title">Gmail Accounts</span>
            <span style={{ fontFamily: 'var(--mono)', fontSize: 9, color: 'var(--text3)', letterSpacing: '0.1em' }}>
              CONNECT TO SCAN FOR SUBSCRIPTIONS
            </span>
          </div>
          <div className="panel-body">
            {gmailAccounts.length === 0 ? (
              <div style={{ color: 'var(--text3)', fontFamily: 'var(--mono)', fontSize: 11, marginBottom: 16 }}>
                No accounts connected yet.
              </div>
            ) : (
              <table className="data-table" style={{ marginBottom: 16 }}>
                <thead>
                  <tr>
                    <th>Email</th>
                    <th>Label</th>
                    <th>Connected</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {gmailAccounts.map(a => (
                    <tr key={a.email}>
                      <td className="td-mono td-primary">{a.email}</td>
                      <td>{a.label || '—'}</td>
                      <td className="td-mono" style={{ fontSize: 11 }}>{a.connectedAt ? new Date(a.connectedAt).toLocaleDateString() : '—'}</td>
                      <td><span className={`badge ${a.accessToken ? 'badge-active' : 'badge-unknown'}`}>{a.accessToken ? 'Connected' : 'Token missing'}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            <div style={{ color: 'var(--text3)', fontSize: 12, lineHeight: 1.8 }}>
              To connect additional Gmail accounts, sign into each at{' '}
              <span style={{ fontFamily: 'var(--mono)', color: 'var(--text2)' }}>gmail.com</span>{' '}
              then use Google account switcher in the sign-in flow. Gmail scanner runs every 6 hours automatically.
            </div>
            <button className="btn btn-primary" style={{ marginTop: 16 }} onClick={runScan} disabled={scanning}>
              {scanning ? 'SCANNING...' : 'RUN SCAN NOW'}
            </button>
          </div>
        </div>

        {/* Alert Thresholds */}
        <div className="panel" style={{ marginBottom: 20 }}>
          <div className="panel-header">
            <span className="panel-title">Alert Thresholds</span>
          </div>
          <div className="panel-body" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 20 }}>
            <div>
              <label className="field-label">Alert when credits below ($)</label>
              <input type="number" value={lowCredits} onChange={e => setLowCredits(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Alert when daily API spend exceeds ($)</label>
              <input type="number" value={highDaily} onChange={e => setHighDaily(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Alert before renewal (days)</label>
              <input type="number" value={renewalDays} onChange={e => setRenewalDays(e.target.value)} />
            </div>
          </div>
        </div>

        <button className="btn btn-primary" onClick={save} disabled={saving}>
          {saving ? 'SAVING...' : 'SAVE SETTINGS'}
        </button>
      </main>
    </div>
  )
}
