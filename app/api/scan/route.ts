import { NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth/config'
import { readConfig, writeConfig } from '@/lib/config'
import { scanAllAccounts } from '@/lib/gmail/scanner'

export async function GET() {
  try {
    const session = await getServerSession(authOptions)
    if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })

    const config = await readConfig(session.accessToken)
    const subscriptions = await scanAllAccounts(config.gmailAccounts)

    await writeConfig(session.accessToken, {
      ...config,
      lastScanAt: new Date().toISOString(),
      subscriptions,
    } as typeof config & { subscriptions: typeof subscriptions })

    return NextResponse.json({ ok: true, count: subscriptions.length, subscriptions })
  } catch (err) {
    console.error('Scan error:', err)
    return NextResponse.json({ error: 'Scan failed' }, { status: 500 })
  }
}
