/**
 * Module 6: Alert Engine
 * Watches for threshold breaches and sends email alerts
 * Reads thresholds from Config Store
 * Knows nothing about UI
 * To add a new alert type: add one rule to the checks array
 */

import { Snapshot } from '../aggregator'
import { AppConfig } from '../config'

export interface Alert {
  type: string
  severity: 'warning' | 'critical'
  message: string
  value: number
  threshold: number
}

export function checkThresholds(
  snapshot: Snapshot,
  config: AppConfig
): Alert[] {
  const alerts: Alert[] = []
  const thresholds = config.alertThresholds

  for (const threshold of thresholds) {
    if (!threshold.enabled) continue

    switch (threshold.type) {
      case 'low_credits': {
        for (const result of snapshot.apiResults) {
          if (result.balance !== null && result.balance < threshold.value) {
            alerts.push({
              type: 'low_credits',
              severity: result.balance < threshold.value / 2 ? 'critical' : 'warning',
              message: `${result.service} credits low: $${result.balance.toFixed(2)} remaining`,
              value: result.balance,
              threshold: threshold.value,
            })
          }
        }
        break
      }

      case 'high_daily_spend': {
        for (const result of snapshot.apiResults) {
          const today = result.dailyUsage[result.dailyUsage.length - 1]
          if (today && today.cost > threshold.value) {
            alerts.push({
              type: 'high_daily_spend',
              severity: today.cost > threshold.value * 2 ? 'critical' : 'warning',
              message: `${result.service} daily spend high: $${today.cost.toFixed(4)} today`,
              value: today.cost,
              threshold: threshold.value,
            })
          }
        }
        break
      }

      case 'renewal_upcoming': {
        for (const renewal of snapshot.upcomingRenewals) {
          if (renewal.daysUntil <= threshold.value) {
            alerts.push({
              type: 'renewal_upcoming',
              severity: renewal.daysUntil <= 2 ? 'critical' : 'warning',
              message: `${renewal.name} renews in ${renewal.daysUntil} day${renewal.daysUntil === 1 ? '' : 's'} — $${renewal.amount}/mo on card ending ${renewal.last4 || 'unknown'}`,
              value: renewal.daysUntil,
              threshold: threshold.value,
            })
          }
        }
        break
      }
    }
  }

  // Always alert on failed payments
  for (const sub of snapshot.failedPayments) {
    alerts.push({
      type: 'payment_failed',
      severity: 'critical',
      message: `Payment failed for ${sub.name} — $${sub.amount}/mo on card ending ${sub.paymentMethod.last4 || 'unknown'}`,
      value: sub.amount,
      threshold: 0,
    })
  }

  return alerts
}

export function formatAlertEmail(alerts: Alert[], snapshot: Snapshot): string {
  const lines: string[] = [
    `AI Spend Dashboard — Alert Summary`,
    `Generated: ${new Date().toLocaleString()}`,
    ``,
    `ALERTS (${alerts.length})`,
    `${'─'.repeat(40)}`,
  ]

  for (const alert of alerts) {
    lines.push(`[${alert.severity.toUpperCase()}] ${alert.message}`)
  }

  lines.push(``)
  lines.push(`CURRENT TOTALS`)
  lines.push(`${'─'.repeat(40)}`)
  lines.push(`Monthly subscriptions: $${snapshot.subscriptionMonthlyTotal.toFixed(2)}`)
  lines.push(`API spend (30d): $${snapshot.apiMonthlySpend.toFixed(4)}`)
  lines.push(`Total monthly estimate: $${snapshot.totalMonthlyEstimate.toFixed(2)}`)

  if (snapshot.upcomingRenewals.length > 0) {
    lines.push(``)
    lines.push(`UPCOMING RENEWALS`)
    lines.push(`${'─'.repeat(40)}`)
    for (const r of snapshot.upcomingRenewals) {
      lines.push(`${r.name} — $${r.amount}/mo — ${r.daysUntil}d — card ****${r.last4 || '????'}`)
    }
  }

  return lines.join('\n')
}
