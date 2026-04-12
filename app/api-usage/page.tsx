'use client'
import { useEffect, useState } from 'react'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { Sidebar } from '@/components/Sidebar'
import type { Snapshot } from '@/lib/aggregator'
import type { ConnectorResult } from '@/lib/connectors'

function fmtTokens(n: number) {
  if (n >= 1e9) return (n / 1e9).toFixed(2) + 'B'
  if (n >= 1e6) return (n / 1e6).toFixed(2) + 'M'
  if (n >= 1e3) return (n / 1e3).toFixed(1) + 'K'
  return n.toString()
}

function SparkBar({ data }: { data: number[] }) {
  const max = Math.max(...data, 0.0001)
  return (
    <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 32, width: 120 }}>
      {data.slice(-14).map((v, i) => (
        <div
          key={i}
          style={{
            flex: 1,
            height: `${Math.max(2, (v / max) * 100)}%`,
            background: v > max * 0.7 ? 'var(--warn)' : 'var(--accent3)',
            borderRadius: 1,
            opacity: 0.7 + (i / data.length) * 0.3,
          }}
        />
      ))}
    </div>
  )
}

export default function ApiUsagePage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)

  useEffect(() => {
    if (status === 'unauthenticated') router.push('/login')
  }, [status, router])

  useEffect(() => {
    if (status === 'authenticated') {
      fetch('/api/snapshot').then(r => r.json()).then(d => setSnapshot(d.snapshot))
    }
  }, [status])

  const results: ConnectorResult[] = snapshot?.apiResults || []

  return (
    <div className="shell">
      <Sidebar />
      <main className="main">
        <div className="page-header">
          <div>
            <div className="page-title">Live</div>
            <h1 className="page-heading">API Usage</h1>
          </div>
        </div>

        {results.length === 0 && (
          <div className="panel">
            <div className="panel-body" style={{ textAlign: 'center', padding: 60, color: 'var(--text3)', fontFamily: 'var(--mono)', fontSize: 11 }}>
              {snapshot ? 'NO API KEYS CONFIGURED — ADD IN SETTINGS' : 'LOADING...'}
            </div>
          </div>
        )}

        {results.map(r => (
          <div key={r.service} className="panel" style={{ marginBottom: 20 }}>
            <div className="panel-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <span className={`status-indicator ${r.error ? 'dead' : 'live'}`} />
                <span className="panel-title">{r.service}</span>
              </div>
              {r.error && (
                <span style={{ fontFamily: 'var(--mono)', fontSize: 10, color: 'var(--danger)' }}>{r.error}</span>
              )}
            </div>

            {/* Service metrics */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 1, background: 'var(--border)', borderBottom: '1px solid var(--border)' }}>
              {[
                { label: '30d Spend', value: `$${r.totalCost.toFixed(4)}`, accent: true },
                { label: 'Input Tokens', value: fmtTokens(r.totalInputTokens) },
                { label: 'Output Tokens', value: fmtTokens(r.totalOutputTokens) },
                { label: 'Credit Balance', value: r.balance !== null ? `$${r.balance.toFixed(2)}` : 'N/A' },
                { label: 'Trend (14d)', value: null, spark: r.dailyUsage.map(d => d.cost) },
              ].map((m, i) => (
                <div key={i} style={{ background: 'var(--surface)', padding: '16px 20px' }}>
                  <div className="metric-label">{m.label}</div>
                  {m.spark ? (
                    <SparkBar data={m.spark} />
                  ) : (
                    <div className={`metric-value ${m.accent ? 'metric-accent' : ''}`} style={{ fontSize: 20 }}>
                      {m.value}
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Daily breakdown */}
            {r.dailyUsage.length > 0 && (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th style={{ textAlign: 'right' }}>Input</th>
                    <th style={{ textAlign: 'right' }}>Output</th>
                    <th style={{ textAlign: 'right' }}>Cost</th>
                    <th>Distribution</th>
                  </tr>
                </thead>
                <tbody>
                  {[...r.dailyUsage].reverse().slice(0, 14).map(d => {
                    const maxCost = Math.max(...r.dailyUsage.map(x => x.cost), 0.0001)
                    const pct = (d.cost / maxCost * 100).toFixed(0)
                    return (
                      <tr key={d.date}>
                        <td className="td-mono">{d.date}</td>
                        <td className="td-mono" style={{ textAlign: 'right' }}>{fmtTokens(d.inputTokens)}</td>
                        <td className="td-mono" style={{ textAlign: 'right' }}>{fmtTokens(d.outputTokens)}</td>
                        <td className="td-accent" style={{ textAlign: 'right' }}>${d.cost.toFixed(4)}</td>
                        <td style={{ width: 140 }}>
                          <div className="mini-bar-bg">
                            <div className="mini-bar-fill" style={{ width: `${pct}%` }} />
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        ))}
      </main>
    </div>
  )
}
