/**
 * Connector Registry
 * To add a new API service: import it here and add to CONNECTORS map
 * The aggregator calls this index — never individual connectors directly
 */

import { getUsage as getAnthropicUsage } from './anthropic'
import { getUsage as getOpenAIUsage } from './openai'
import type { ConnectorResult } from './anthropic'
import type { ApiKey } from '../config'

export type { ConnectorResult }

const CONNECTORS: Record<string, (key: string, days: number) => Promise<ConnectorResult>> = {
  anthropic: getAnthropicUsage,
  openai: getOpenAIUsage,
}

export async function fetchAllApiUsage(
  apiKeys: ApiKey[],
  days = 30
): Promise<ConnectorResult[]> {
  const results: ConnectorResult[] = []

  for (const { service, key } of apiKeys) {
    const connector = CONNECTORS[service]
    if (!connector) continue
    const result = await connector(key, days)
    results.push(result)
  }

  return results
}

export function getTotalApiSpend(results: ConnectorResult[]): number {
  return results.reduce((sum, r) => sum + r.totalCost, 0)
}
