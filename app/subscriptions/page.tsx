'use client'
import { useEffect, useState } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Sidebar } from '@/components/Sidebar'
import type { Snapshot } from '@/lib/aggregator'
import type { Subscription } from '@/lib/subscriptions'

export default function SubscriptionsPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [filter, setFilter] = useState<'all' | 'active' | 'failed'>('all')

  useEffect(() => {
    if (status === 'unauthenticated') router.push('/login')
  }, [status, router])

  useEffect(() => {
    if (status === 'authenticated') {
      fetch('/api/snapshot').then(r => r.json()).then(d => setSnapshot(d.snapshot))
    }
  }, [status])

  const subs: Subscription[] = snapshot?.subscriptions || []
  const filtered = subs.filter(s => filter === 'all' ? true : s.status === filter)
  const totalMonthly = subs.filter(s => s.status === 'active').reduce((sum, s) => sum + s.amount, 0)

  return (
    <div className="shell">
      <Sidebar />
      <main className="main">
        <div className="page-header">
          <div>
            <div className="page-title">Spend</div>
            <h1 className="page-heading">Subscriptions</h1>
          </div>
          <div style={{ fontFamily: 'var(--mono)', fontSize: 11, color: 'var(--text3)', textAlign: 'right' }}>
            <div style={{ fontSize: 24, color: 'var(--accent2)', letterSpacing: '-0.04em' }}>
              ${totalMonthly.toFixed(2)}
            </div>
            <div>/ month active</div>
          </div>
        </div>

        {/* Filter tabs */}
        <div style={{ display: 'flex', gap: 4, marginBottom: 20 }}>
          {(['all', 'active', 'failed'] as const).map(f => (
            <button
              key={f}
              className={`btn ${filter === f ? 'btn-primary' : ''}`}
              onClick={() => setFilter(f)}
            >
              {f.toUpperCase()}
            </button>
          ))}
        </div>

        <div className="panel">
          {filtered.length === 0 ? (
            <div className="panel-body" style={{ textAlign: 'center', padding: 60, color: 'var(--text3)', fontFamily: 'var(--mono)', fontSize: 11 }}>
              {snapshot ? 'NO SUBSCRIPTIONS FOUND — RUN A SCAN IN SETTINGS' : 'LOADING...'}
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Service</th>
                  <th>Amount</th>
                  <th>Card</th>
                  <th>Billing Day</th>
                  <th>Entity</th>
                  <th>Billing Account</th>
                  <th>Status</th>
                  <th>Last Receipt</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(s => (
                  <tr key={s.id}>
                    <td className="td-primary td-mono">{s.name}</td>
                    <td className="td-accent">
                      ${s.amount.toFixed(2)}
                      {s.seats && <span style={{ fontSize: 10, color: 'var(--text3)', marginLeft: 4 }}>×{s.seats}</span>}
                    </td>
                    <td className="td-mono">{s.paymentMethod.last4 ? `****${s.paymentMethod.last4}` : '—'}</td>
                    <td className="td-mono">{s.billingDay || '—'}</td>
                    <td style={{ fontSize: 12 }}>{s.bookkeepingEntity}</td>
                    <td style={{ fontSize: 11, color: 'var(--text3)' }}>{s.billingEmail}</td>
                    <td>
                      <span className={`badge badge-${s.status}`}>{s.status}</span>
                    </td>
                    <td className="td-mono" style={{ fontSize: 11 }}>{s.lastReceiptDate || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  )
}
