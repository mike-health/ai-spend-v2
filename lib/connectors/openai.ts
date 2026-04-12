/**
 * OpenAI API Connector
 * Same interface as anthropic.ts
 */

import type { ConnectorResult } from './anthropic'

export async function getUsage(apiKey: string, days = 30): Promise<ConnectorResult> {
  const result: ConnectorResult = {
    service: 'OpenAI',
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

    // OpenAI usage endpoint
    const startDate = start.toISOString().slice(0, 10)
    const endDate = end.toISOString().slice(0, 10)

    const res = await fetch(
      `https://api.openai.com/v1/usage?start_date=${startDate}&end_date=${endDate}`,
      {
        headers: {
          Authorization: `Bearer ${apiKey}`,
        },
      }
    )

    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      result.error = err?.error?.message || `HTTP ${res.status}`
      return result
    }

    const data = await res.json()

    // OpenAI returns daily aggregates
    for (const day of data.data || []) {
      const cost = (day.cost || 0) / 100 // OpenAI returns cents
      result.dailyUsage.push({
        date: day.aggregation_timestamp
          ? new Date(day.aggregation_timestamp * 1000).toISOString().slice(0, 10)
          : startDate,
        inputTokens: day.n_context_tokens_total || 0,
        outputTokens: day.n_generated_tokens_total || 0,
        cost,
        models: [],
      })
      result.totalCost += cost
      result.totalInputTokens += day.n_context_tokens_total || 0
      result.totalOutputTokens += day.n_generated_tokens_total || 0
    }
  } catch (err: unknown) {
    result.error = err instanceof Error ? err.message : 'Unknown error'
  }

  return result
}
