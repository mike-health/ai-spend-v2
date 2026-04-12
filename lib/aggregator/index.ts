/**
 * Module 7: Data Aggregator
 * The only module that knows about multiple data sources
 * Combines API connectors + subscription registry into unified snapshot
 * Saves snapshot to Config Store with timestamp
 */

import { fetchAllApiUsage, getTotalApiSpend, ConnectorResult } from '../connectors'
import { scanAllAccounts } from '../gmail/scanner'
import { Subscription } from '../subscriptions'
import { readConfig, writeConfig, AppConfig } from '../config'

export interface Snapshot {
  generatedAt: string

  // Flat subscriptions total
  subscriptionMonthlyTotal: number
  subscriptionAnnualTotal: number
  subscriptions: Subscription[]

  // API usage total
  apiMonthlySpend: number
  apiResults: ConnectorResult[]

  // Combined
  totalMonthlyEstimate: number
  totalAnnualEstimate: number

  // Upcoming renewals (next 14 days)
  upcomingRenewals: UpcomingRenewal[]

  // Failed payments
  failedPayments: Subscription[]

  // Payment method breakdown (for bookkeeping)
  paymentMethodBreakdown: PaymentBreakdown[]

  // Per entity breakdown
  entityBreakdown: EntityBreakdown[]
}

export interface UpcomingRenewal {
  name: string
  amount: number
  daysUntil: number
  renewalDate: string
  billingEmail: string
  last4: string | null
  bookkeepingEntity: string
}

export interface PaymentBreakdown {
  last4: string | null
  brand: string | null
  monthlyTotal: number
  subscriptions: string[]
}

export interface EntityBreakdown {
  entity: string
  monthlyTotal: number
  subscriptions: string[]
}

function calcUpcomingRenewals(subs: Subscription[]): UpcomingRenewal[] {
  const now = new Date()
  const upcoming: UpcomingRenewal[] = []

  for (const sub of subs) {
    if (sub.status !== 'active' || !sub.billingDay) continue

    const thisMonth = new Date(now.getFullYear(), now.getMonth(), sub.billingDay)
    const nextMonth = new Date(now.getFullYear(), now.getMonth() + 1, sub.billingDay)
    const renewalDate = thisMonth > now ? thisMonth : nextMonth
    const daysUntil = Math.ceil((renewalDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))

    if (daysUntil <= 14) {
      upcoming.push({
        name: sub.name,
        amount: sub.amount,
        daysUntil,
        renewalDate: renewalDate.toISOString().slice(0, 10),
        billingEmail: sub.billingEmail,
        last4: sub.paymentMethod.last4,
        bookkeepingEntity: sub.bookkeepingEntity,
      })
    }
  }

  return upcoming.sort((a, b) => a.daysUntil - b.daysUntil)
}

function calcPaymentBreakdown(subs: Subscription[]): PaymentBreakdown[] {
  const map = new Map<string, PaymentBreakdown>()

  for (const sub of subs) {
    if (sub.status !== 'active') continue
    const key = sub.paymentMethod.last4 || 'unknown'
    if (!map.has(key)) {
      map.set(key, {
        last4: sub.paymentMethod.last4,
        brand: sub.paymentMethod.brand,
        monthlyTotal: 0,
        subscriptions: [],
      })
    }
    const entry = map.get(key)!
    entry.monthlyTotal += sub.amount
    entry.subscriptions.push(sub.name)
  }

  return Array.from(map.values()).sort((a, b) => b.monthlyTotal - a.monthlyTotal)
}

function calcEntityBreakdown(subs: Subscription[]): EntityBreakdown[] {
  const map = new Map<string, EntityBreakdown>()

  for (const sub of subs) {
    if (sub.status !== 'active') continue
    const entity = sub.bookkeepingEntity
    if (!map.has(entity)) {
      map.set(entity, { entity, monthlyTotal: 0, subscriptions: [] })
    }
    const entry = map.get(entity)!
    entry.monthlyTotal += sub.amount
    entry.subscriptions.push(sub.name)
  }

  return Array.from(map.values()).sort((a, b) => b.monthlyTotal - a.monthlyTotal)
}

export async function generateSnapshot(
  config: AppConfig,
  accessToken: string
): Promise<Snapshot> {
  // Fetch API usage
  const apiResults = await fetchAllApiUsage(config.apiKeys, 30)
  const apiMonthlySpend = getTotalApiSpend(apiResults)

  // Use stored subscriptions (updated by scanner separately)
  const subscriptions = (config as AppConfig & { subscriptions?: Subscription[] }).subscriptions || []
  const activeSubs = subscriptions.filter(s => s.status === 'active')
  const subscriptionMonthlyTotal = activeSubs.reduce((sum, s) => sum + s.amount, 0)

  const snapshot: Snapshot = {
    generatedAt: new Date().toISOString(),
    subscriptionMonthlyTotal,
    subscriptionAnnualTotal: subscriptionMonthlyTotal * 12,
    subscriptions,
    apiMonthlySpend,
    apiResults,
    totalMonthlyEstimate: subscriptionMonthlyTotal + apiMonthlySpend,
    totalAnnualEstimate: (subscriptionMonthlyTotal + apiMonthlySpend) * 12,
    upcomingRenewals: calcUpcomingRenewals(subscriptions),
    failedPayments: subscriptions.filter(s => s.status === 'failed'),
    paymentMethodBreakdown: calcPaymentBreakdown(subscriptions),
    entityBreakdown: calcEntityBreakdown(subscriptions),
  }

  // Save snapshot to config store
  await writeConfig(accessToken, {
    ...config,
    lastRefreshAt: snapshot.generatedAt,
    lastSnapshot: snapshot,
  })

  return snapshot
}
