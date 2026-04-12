'use client'
import { useEffect, useState, useCallback } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Sidebar } from '@/components/Sidebar'
import type { Snapshot } from '@/lib/aggregator'

function fmt(n: number, decimals = 2) {
  return '$' + n.toFixed(decimals)
}

function fmtTokens(n: number) {
  if (n >= 1e9) return (n / 1e9).toFixed(2) + 'B'
  if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M'
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K'
  return n.toString()
}

export default function OverviewPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [lastRefresh, setLastRefresh] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  useEffect(() => {
    if (status === 'unauthenticated') router.push('/login')
  }, [status, router])

  const loadSnapshot = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch('/api/snapshot')
      const data = await res.json()
      setSnapshot(data.snapshot)
      setLastRefresh(data.lastRefreshAt)
    } finally {
      setLoading(false)
    }
  }, [])

  const refresh = async () => {
    setRefreshing(true)
    try {
      const res = await fetch('/api/refresh')
      const data = await res.json()
      setSnapshot(data.snapshot)
      setLastRefresh(data.snapshot?.generatedAt)
    } finally {
      setRefreshing(false)
    }
  }

  useEffect(() => {
    if (status === 'authenticated') loadSnapshot()
  }, [status, loadSnapshot])

  if (status === 'loading') return null

  const noData = !snapshot

  return (
    <div className="shell">
      <Sidebar />
      <main className="main">
        <div className="page-header">
          <div>
            <div className="page-title">Dashboard</div>
            <h1 className="page-heading">Overview</h1>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            {lastRefresh && (
              <span style={{ fontFamily: 'var(--mono)', fontSize: 10, color: 'var(--text3)', letterSpacing: '0.1em' }}>
                {new Date(lastRefresh).toLocaleString()}
              </span>
            )}
            <button className="btn btn-primary" onClick={refresh} disabled={refreshing}>
              {refreshing ? 'PULLING DATA...' : 'REFRESH'}
            </button>
          </div>
        </div>

        {/* Alert banners */}
        {snapshot?.failedPayments && snapshot.failedPayments.length > 0 && (
          <div className="alert-banner alert-banner-crit" style={{ marginBottom: 20 }}>
            <span className="status-indicator dead" />
            {snapshot.failedPayments.length} failed payment{snapshot.failedPayments.length > 1 ? 's' : ''} detected —{' '}
            {snapshot.failedPayments.map(s => s.name).join(', ')}
          </div>
        )}

        {snapshot?.upcomingRenewals && snapshot.upcomingRenewals.filter(r => r.daysUntil <= 3).map(r => (
          <div key={r.name} className="alert-banner alert-banner-warn" style={{ marginBottom: 8 }}>
            <span className="status-indicator warn" />
            {r.name} renews in {r.daysUntil} day{r.daysUntil === 1 ? '' : 's'} — {fmt(r.amount)}/mo
            {r.last4 ? ` · card ****${r.last4}` : ''}
          </div>
        ))}

        {/* Top metrics */}
        <div className="metrics-grid">
          <div className="metric-card">
            <div className="metric-label">Total Monthly</div>
            <div className={`metric-value ${noData ? 'skeleton' : ''}`} style={{ minHeight: 34 }}>
              {snapshot ? fmt(snapshot.totalMonthlyEstimate) : ''}
              {snapshot && <span className="metric-value-unit">usd</span>}
            </div>
            <div className="metric-sub">subscriptions + api</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Subscriptions</div>
            <div className={`metric-value metric-accent ${noData ? 'skeleton' : ''}`} style={{ minHeight: 34 }}>
              {snapshot ? fmt(snapshot.subscriptionMonthlyTotal) : ''}
            </div>
            <div className="metric-sub">{snapshot?.subscriptions?.filter(s => s.status === 'active').length ?? 0} active</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">API Spend (30d)</div>
            <div className={`metric-value ${noData ? 'skeleton' : ''}`} style={{ minHeight: 34 }}>
              {snapshot ? fmt(snapshot.apiMonthlySpend, 4) : ''}
            </div>
            <div className="metric-sub">{snapshot?.apiResults?.length ?? 0} services</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Annual Projection</div>
            <div className={`metric-value ${noData ? 'skeleton' : ''}`} style={{ minHeight: 34 }}>
              {snapshot ? fmt(snapshot.totalAnnualEstimate, 0) : ''}
            </div>
            <div className="metric-sub">at current rate</div>
          </div>

          <div className="metric-card">
            <div className="metric-label">Renewals (14d)</div>
            <div className={`metric-value ${(snapshot?.upcomingRenewals?.length ?? 0) > 0 ? 'metric-warn' : ''} ${noData ? 'skeleton' : ''}`} style={{ minHeight: 34 }}>
              {snapshot ? snapshot.upcomingRenewals.length : ''}
            </div>
            <div className="metric-sub">upcoming charges</div>
          </div>
        </div>

        {/* Upcoming renewals */}
        {snapshot?.upcomingRenewals && snapshot.upcomingRenewals.length > 0 && (
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">Upcoming Renewals</span>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Service</th>
                  <th>Renews In</th>
                  <th>Amount</th>
                  <th>Card</th>
                  <th>Entity</th>
                  <th>Billing Account</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.upcomingRenewals.map(r => (
                  <tr key={r.name + r.renewalDate}>
                    <td className="td-primary td-mono">{r.name}</td>
                    <td className={r.daysUntil <= 3 ? 'td-warn td-mono' : 'td-mono'}>
                      {r.daysUntil}d
                    </td>
                    <td className="td-accent">{fmt(r.amount)}</td>
                    <td className="td-mono">{r.last4 ? `****${r.last4}` : '—'}</td>
                    <td>{r.bookkeepingEntity}</td>
                    <td style={{ fontSize: 11, color: 'var(--text3)' }}>{r.billingEmail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Payment method breakdown */}
        {snapshot?.paymentMethodBreakdown && snapshot.paymentMethodBreakdown.length > 0 && (
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">By Payment Method</span>
              <span style={{ fontFamily: 'var(--mono)', fontSize: 9, color: 'var(--text3)', letterSpacing: '0.1em' }}>
                FOR BOOKKEEPING
              </span>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Card</th>
                  <th>Brand</th>
                  <th>Monthly Total</th>
                  <th>Subscriptions</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.paymentMethodBreakdown.map(p => (
                  <tr key={p.last4 || 'unknown'}>
                    <td className="td-mono td-primary">{p.last4 ? `****${p.last4}` : 'Unknown'}</td>
                    <td className="td-mono">{p.brand || '—'}</td>
                    <td className="td-accent">{fmt(p.monthlyTotal)}</td>
                    <td style={{ fontSize: 11, color: 'var(--text3)' }}>{p.subscriptions.join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Entity breakdown */}
        {snapshot?.entityBreakdown && snapshot.entityBreakdown.length > 0 && (
          <div className="panel">
            <div className="panel-header">
              <span className="panel-title">By Bookkeeping Entity</span>
            </div>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Entity</th>
                  <th>Monthly</th>
                  <th>Annual</th>
                  <th>Services</th>
                  <th>Share</th>
                </tr>
              </thead>
              <tbody>
                {snapshot.entityBreakdown.map(e => {
                  const pct = snapshot.subscriptionMonthlyTotal > 0
                    ? (e.monthlyTotal / snapshot.subscriptionMonthlyTotal * 100)
                    : 0
                  return (
                    <tr key={e.entity}>
                      <td className="td-primary">{e.entity}</td>
                      <td className="td-accent">{fmt(e.monthlyTotal)}</td>
                      <td className="td-mono">{fmt(e.monthlyTotal * 12, 0)}</td>
                      <td style={{ fontSize: 11, color: 'var(--text3)' }}>{e.subscriptions.join(', ')}</td>
                      <td style={{ width: 120 }}>
                        <div className="mini-bar-bg">
                          <div className="mini-bar-fill" style={{ width: `${pct.toFixed(1)}%` }} />
                        </div>
                        <span style={{ fontFamily: 'var(--mono)', fontSize: 10, color: 'var(--text3)' }}>
                          {pct.toFixed(0)}%
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        {noData && !loading && (
          <div className="panel">
            <div className="panel-body" style={{ textAlign: 'center', padding: 60 }}>
              <div style={{ fontFamily: 'var(--mono)', fontSize: 10, letterSpacing: '0.2em', color: 'var(--text3)', marginBottom: 16 }}>
                NO DATA
              </div>
              <div style={{ color: 'var(--text2)', marginBottom: 24 }}>
                Go to Settings to add your API keys and Gmail accounts,<br />then click Refresh to pull live data.
              </div>
              <button className="btn btn-primary" onClick={refresh}>
                Pull Data Now
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
