/**
 * Module 4: Subscription Registry
 * Single source of truth for all known subscriptions
 * Populated by Gmail Scanner + manual UI entry
 * To add a new subscription type: add one entry to the registry
 */

export type SubscriptionStatus = 'active' | 'failed' | 'cancelled' | 'unknown'
export type BookkeepingEntity = 'Pacific Hyperbarics' | 'Health.ai' | 'Cypress HBOT' | 'Personal' | 'Other'

export interface PaymentMethod {
  last4: string | null        // Last 4 digits of card
  brand: string | null        // Visa, Mastercard, Amex, etc.
  bankName: string | null     // If bank account
  autoDetected: boolean       // true = parsed from email, false = manual
}

export interface Subscription {
  id: string                  // Unique — service slug + account email
  name: string                // e.g. "ChatGPT Business"
  vendor: string              // e.g. "OpenAI"
  category: 'ai_model' | 'dev_tool' | 'productivity' | 'medical' | 'other'
  amount: number              // Monthly USD
  billingDay: number | null   // Day of month (1-31)
  billingEmail: string        // Which of Mike's accounts receives the receipt
  billingAccountName: string  // e.g. "Hyperbaric Management Workspace"
  paymentMethod: PaymentMethod
  status: SubscriptionStatus
  bookkeepingEntity: BookkeepingEntity
  seats: number | null        // For per-seat plans
  pricePerSeat: number | null
  lastReceiptDate: string | null
  nextRenewalDate: string | null
  autoDetected: boolean       // true = found by Gmail Scanner
  notes: string
}

// Known AI service vendors for Gmail Scanner pattern matching
export const KNOWN_VENDORS: Record<string, { name: string; category: Subscription['category'] }> = {
  'openai.com': { name: 'OpenAI', category: 'ai_model' },
  'tm.openai.com': { name: 'OpenAI', category: 'ai_model' },
  'anthropic.com': { name: 'Anthropic', category: 'ai_model' },
  'perplexity.ai': { name: 'Perplexity', category: 'ai_model' },
  'x.ai': { name: 'xAI / Grok', category: 'ai_model' },
  'midjourney.com': { name: 'Midjourney', category: 'ai_model' },
  'elevenlabs.io': { name: 'ElevenLabs', category: 'ai_model' },
  'cursor.sh': { name: 'Cursor', category: 'dev_tool' },
  'replit.com': { name: 'Replit', category: 'dev_tool' },
  'notion.so': { name: 'Notion', category: 'productivity' },
  'lovable.dev': { name: 'Lovable', category: 'dev_tool' },
  'woundreference.com': { name: 'Wound Reference', category: 'medical' },
  'digits.com': { name: 'Digits Financial', category: 'productivity' },
}

// Parse card last 4 from Stripe receipt email body
export function extractPaymentInfo(emailBody: string): PaymentMethod {
  const last4Match = emailBody.match(/ending in (\d{4})/i) ||
                     emailBody.match(/card ending (\d{4})/i) ||
                     emailBody.match(/\*{4}\s*(\d{4})/i)

  const brandMatch = emailBody.match(/\b(Visa|Mastercard|Amex|American Express|Discover)\b/i)

  return {
    last4: last4Match?.[1] || null,
    brand: brandMatch?.[1] || null,
    bankName: null,
    autoDetected: true,
  }
}

// Parse amount from email body
export function extractAmount(emailBody: string): number | null {
  const match = emailBody.match(/\$\s*([\d,]+\.?\d*)/i)
  if (!match) return null
  return parseFloat(match[1].replace(',', ''))
}

export function generateId(vendor: string, billingEmail: string, workspaceName?: string): string {
  const base = `${vendor}-${billingEmail}-${workspaceName || ''}`.toLowerCase()
  return base.replace(/[^a-z0-9-]/g, '-').replace(/-+/g, '-')
}
