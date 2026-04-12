import { NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth/config'
import { readConfig } from '@/lib/config'

export async function GET() {
  const session = await getServerSession(authOptions)
  if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })

  const config = await readConfig(session.accessToken)
  const snapshot = config.lastSnapshot || null

  return NextResponse.json({ snapshot, lastRefreshAt: config.lastRefreshAt })
}
