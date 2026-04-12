import { NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth/config'
import { readConfig } from '@/lib/config'
import { generateSnapshot } from '@/lib/aggregator'

export async function GET() {
  try {
    const session = await getServerSession(authOptions)
    if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })

    const config = await readConfig(session.accessToken)
    const snapshot = await generateSnapshot(config, session.accessToken)

    return NextResponse.json({ ok: true, snapshot })
  } catch (err) {
    console.error('Refresh error:', err)
    return NextResponse.json({ error: 'Refresh failed' }, { status: 500 })
  }
}
