import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth'
import { authOptions } from '@/lib/auth/config'
import { readConfig, updateConfig } from '@/lib/config'

export async function GET() {
  const session = await getServerSession(authOptions)
  if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  if (session.role !== 'admin') return NextResponse.json({ error: 'Forbidden' }, { status: 403 })

  const config = await readConfig(session.accessToken)

  // Redact API key values before sending to client
  const safe = {
    ...config,
    apiKeys: config.apiKeys.map(k => ({
      ...k,
      key: k.key.slice(0, 8) + '••••••••••••••••',
    })),
  }

  return NextResponse.json(safe)
}

export async function POST(req: NextRequest) {
  const session = await getServerSession(authOptions)
  if (!session) return NextResponse.json({ error: 'Unauthorized' }, { status: 401 })
  if (session.role !== 'admin') return NextResponse.json({ error: 'Forbidden' }, { status: 403 })

  const body = await req.json()
  const updated = await updateConfig(session.accessToken, body)

  return NextResponse.json({ ok: true, config: updated })
}
