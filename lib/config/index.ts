/**
 * Module 2: Config Store
 * Single source of truth — reads/writes config.json in Google Drive
 * All other modules read through this module, never directly from Drive
 * To switch storage backend: edit only this file
 */

import { google } from 'googleapis'

const CONFIG_FILENAME = 'ai-spend-config.json'

export interface GmailAccount {
  email: string
  label: string // e.g. "Pacific Hyperbarics", "Health.ai"
  accessToken?: string
  refreshToken?: string
  connectedAt?: string
}

export interface ApiKey {
  service: 'anthropic' | 'openai' | 'google'
  key: string
  addedAt: string
}

export interface AlertThreshold {
  type: 'low_credits' | 'high_daily_spend' | 'renewal_upcoming'
  service?: string
  value: number // dollars or days
  enabled: boolean
}

export interface AppConfig {
  version: string
  gmailAccounts: GmailAccount[]
  apiKeys: ApiKey[]
  alertThresholds: AlertThreshold[]
  alertEmail: string
  lastScanAt?: string
  lastRefreshAt?: string
  lastSnapshot?: object
}

const DEFAULT_CONFIG: AppConfig = {
  version: '1.0',
  gmailAccounts: [],
  apiKeys: [],
  alertThresholds: [
    { type: 'low_credits', value: 20, enabled: true },
    { type: 'high_daily_spend', value: 10, enabled: true },
    { type: 'renewal_upcoming', value: 7, enabled: true },
  ],
  alertEmail: process.env.ADMIN_EMAIL || 'mike@health.ai',
}

function getDriveClient(accessToken: string) {
  const auth = new google.auth.OAuth2()
  auth.setCredentials({ access_token: accessToken })
  return google.drive({ version: 'v3', auth })
}

async function findConfigFile(drive: ReturnType<typeof google.drive>): Promise<string | null> {
  const res = await drive.files.list({
    q: `name='${CONFIG_FILENAME}' and trashed=false`,
    fields: 'files(id, name)',
    spaces: 'drive',
  })
  return res.data.files?.[0]?.id || null
}

export async function readConfig(accessToken: string): Promise<AppConfig> {
  try {
    const drive = getDriveClient(accessToken)
    const fileId = await findConfigFile(drive)
    if (!fileId) return DEFAULT_CONFIG

    const res = await drive.files.get(
      { fileId, alt: 'media' },
      { responseType: 'text' }
    )
    return { ...DEFAULT_CONFIG, ...(JSON.parse(res.data as string)) }
  } catch {
    return DEFAULT_CONFIG
  }
}

export async function writeConfig(accessToken: string, config: AppConfig): Promise<void> {
  const drive = getDriveClient(accessToken)
  const content = JSON.stringify(config, null, 2)
  const media = { mimeType: 'application/json', body: content }
  const fileId = await findConfigFile(drive)

  if (fileId) {
    await drive.files.update({ fileId, media })
  } else {
    await drive.files.create({
      requestBody: { name: CONFIG_FILENAME },
      media,
      fields: 'id',
    })
  }
}

export async function updateConfig(
  accessToken: string,
  updates: Partial<AppConfig>
): Promise<AppConfig> {
  const current = await readConfig(accessToken)
  const updated = { ...current, ...updates }
  await writeConfig(accessToken, updated)
  return updated
}
