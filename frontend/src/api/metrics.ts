import axios from 'axios'
import type { DistributionData, PerCaseMetric } from '../types'

const api = axios.create({ baseURL: '/api' })

export async function fetchDistribution(expId: string): Promise<DistributionData[]> {
  const res = await api.get(`/experiments/${expId}/distribution`)
  return res.data
}

export async function fetchPerCaseMetrics(expId: string): Promise<PerCaseMetric[]> {
  const res = await api.get(`/experiments/${expId}/per-case`)
  return res.data
}
