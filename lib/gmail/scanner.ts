/**
 * Module 3: Gmail Scanner
 * Scans multiple Gmail accounts for subscription receipts
 * Returns normalized Subscription objects regardless of source account
 * Knows nothing about UI or alerts
 */

import { google } from 'googleapis'
import type { GmailAccount } from '../config'
import {
  Subscription,
  KNOWN_VENDORS,
  extractPaymentInfo,
  extractAmount,
  generateId,
} from '../subscriptions'

const RECEIPT_QUERY = [
  'from:(openai.com OR anthropic.com OR perplexity.ai OR x.ai OR',
  'midjourney.com OR elevenlabs.io OR cursor.sh OR replit.com OR',
  'notion.so OR stripe.com OR lovable.dev)',
  '(receipt OR invoice OR payment OR subscription OR renewal OR charged)',
  'newer_than:90d',
].join(' ')

function getGmailClient(accessToken: string) {
  const auth = new google.auth.OAuth2()
  auth.setCredentials({ access_token: accessToken })
  return google.gmail({ version: 'v1', auth })
}

function detectVendor(from: string): { name: string; category: Subscription['category'] } | null {
  for (const [domain, info] of Object.entries(KNOWN_VENDORS)) {
    if (from.toLowerCase().includes(domain)) return info
  }
  return null
}

function parseEmailDate(dateStr: string): string {
  try {
    return new Date(dateStr).toISOString().slice(0, 10)
  } catch {
    return new Date().toISOString().slice(0, 10)
  }
}

export async function scanGmailAccount(
  account: GmailAccount
): Promise<Subscription[]> {
  if (!account.accessToken) return []

  const subscriptions: Subscription[] = []

  try {
    const gmail = getGmailClient(account.accessToken)

    const listRes = await gmail.users.messages.list({
      userId: 'me',
      q: RECEIPT_QUERY,
      maxResults: 100,
    })

    const messages = listRes.data.messages || []

    for (const msg of messages) {
      if (!msg.id) continue

      const msgRes = await gmail.users.messages.get({
        userId: 'me',
        id: msg.id,
        format: 'full',
      })

      const headers = msgRes.data.payload?.headers || []
      const from = headers.find(h => h.name === 'From')?.value || ''
      const subject = headers.find(h => h.name === 'Subject')?.value || ''
      const date = headers.find(h => h.name === 'Date')?.value || ''

      const vendor = detectVendor(from)
      if (!vendor) continue

      // Extract body text
      let body = ''
      const parts = msgRes.data.payload?.parts || []
      for (const part of parts) {
        if (part.mimeType === 'text/plain' && part.body?.data) {
          body = Buffer.from(part.body.data, 'base64').toString('utf-8')
          break
        }
      }
      if (!body && msgRes.data.payload?.body?.data) {
        body = Buffer.from(msgRes.data.payload.body.data, 'base64').toString('utf-8')
      }

      const paymentInfo = extractPaymentInfo(body)
      const amount = extractAmount(body)

      // Extract seat count for OpenAI workspace emails
      const seatMatch = body.match(/(\d+)\s+seats?/i) || subject.match(/(\d+)\s+seats?/i)
      const seats = seatMatch ? parseInt(seatMatch[1]) : null

      // Extract workspace/account name
      const workspaceMatch = body.match(/for the\s+(.+?)\s+workspace/i) ||
                             body.match(/workspace:\s+(.+?)[\r\n]/i)
      const workspaceName = workspaceMatch?.[1]?.trim() || ''

      const receiptDate = parseEmailDate(date)
      const id = generateId(vendor.name, account.email, workspaceName)

      // Check if we already have this subscription (deduplicate)
      const existing = subscriptions.find(s => s.id === id)
      if (existing) {
        // Update with more recent receipt data
        if (receiptDate > (existing.lastReceiptDate || '')) {
          existing.lastReceiptDate = receiptDate
          if (amount) existing.amount = amount
          if (paymentInfo.last4) existing.paymentMethod = paymentInfo
          if (seats) existing.seats = seats
        }
        continue
      }

      subscriptions.push({
        id,
        name: subject.includes('Business') ? `${vendor.name} Business`
            : subject.includes('Team') ? `${vendor.name} Team`
            : subject.includes('Pro') ? `${vendor.name} Pro`
            : vendor.name,
        vendor: vendor.name,
        category: vendor.category,
        amount: amount || 0,
        billingDay: new Date(receiptDate).getDate(),
        billingEmail: account.email,
        billingAccountName: workspaceName,
        paymentMethod: paymentInfo,
        status: subject.toLowerCase().includes('fail') || subject.toLowerCase().includes('unsuccessful')
          ? 'failed' : 'active',
        bookkeepingEntity: 'Other', // User sets this in UI
        seats,
        pricePerSeat: seats && amount ? Math.round((amount / seats) * 100) / 100 : null,
        lastReceiptDate: receiptDate,
        nextRenewalDate: null, // Calculated separately
        autoDetected: true,
        notes: workspaceName ? `Workspace: ${workspaceName}` : '',
      })
    }
  } catch (err) {
    console.error(`Scanner error for ${account.email}:`, err)
  }

  return subscriptions
}

export async function scanAllAccounts(
  accounts: GmailAccount[]
): Promise<Subscription[]> {
  const allSubs: Subscription[] = []

  for (const account of accounts) {
    const subs = await scanGmailAccount(account)
    // Merge: if same ID exists from another account, keep higher-confidence one
    for (const sub of subs) {
      const existing = allSubs.find(s => s.id === sub.id)
      if (!existing) {
        allSubs.push(sub)
      }
    }
  }

  return allSubs
}
