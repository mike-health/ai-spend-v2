/**
 * Anthropic API Connector
 * Exports identical interface to all other connectors:
 * { getUsage(), getBalance(), getMeta() }
 * To add a new API service: copy this file, change the endpoints
 */

export interface UsageDay {
  date: string
  inputTokens: number
  outputTokens: number
  cost: number
  models: ModelUsage[]
}

export interface ModelUsage {
  model: string
  inputTokens: number
  outputTokens: number
  inputCost: number
  outputCost: number
  cost: number
}

export interface ConnectorResult {
  service: string
  totalCost: number
  totalInputTokens: number
  totalOutputTokens: number
  dailyUsage: UsageDay[]
  balance: number | null
  currency: string
  error: string | null
}

export async function getUsage(apiKey: string, days = 30): Promise<ConnectorResult> {
  const result: ConnectorResult = {
    service: 'Anthropic',
    totalCost: 0,
    totalInputTokens: 0,
    totalOutputTokens: 0,
    dailyUsage: [],
    balance: null,
    currency: 'USD',
    error: null,
  }

  try {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - days + 1)

    const startDate = start.toISOString().slice(0, 10)
    const endDate = end.toISOString().slice(0, 10)

    const res = await fetch(
      `https://api.anthropic.com/v1/usage?start_date=${startDate}&end_date=${endDate}&granularity=day`,
      {
        headers: {
          'x-api-key': apiKey,
          'anthropic-version': '2023-06-01',
        },
      }
    )

    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      result.error = err?.error?.message || `HTTP ${res.status}`
      return result
    }

    const data = await res.json()

    for (const day of data.data || []) {
      const models: ModelUsage[] = []
      let dayCost = 0
      let dayInput = 0
      let dayOutput = 0

      for (const m of day.models || []) {
        const inputCost = m.input_cost || 0
        const outputCost = m.output_cost || 0
        const cost = inputCost + outputCost
        dayCost += cost
        dayInput += m.input_tokens || 0
        dayOutput += m.output_tokens || 0
        models.push({
          model: m.model,
          inputTokens: m.input_tokens || 0,
          outputTokens: m.output_tokens || 0,
          inputCost,
          outputCost,
          cost,
        })
      }

      result.dailyUsage.push({ date: day.date, inputTokens: dayInput, outputTokens: dayOutput, cost: dayCost, models })
      result.totalCost += dayCost
      result.totalInputTokens += dayInput
      result.totalOutputTokens += dayOutput
    }

    // Try to get balance
    try {
      const balRes = await fetch('https://api.anthropic.com/v1/usage/credits', {
        headers: { 'x-api-key': apiKey, 'anthropic-version': '2023-06-01' },
      })
      if (balRes.ok) {
        const balData = await balRes.json()
        result.balance = balData.balance ?? null
      }
    } catch { /* balance optional */ }

  } catch (err: unknown) {
    result.error = err instanceof Error ? err.message : 'Unknown error'
  }

  return result
}
