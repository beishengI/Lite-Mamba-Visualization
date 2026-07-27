import axios from 'axios'
import type { ExperimentWithMetric, AblationResult, ScatterPoint, RadarData } from '../types'

const api = axios.create({ baseURL: '/api', timeout: 30000 })

export async function fetchExperiments(group?: string): Promise<ExperimentWithMetric[]> {
  const params = group ? { group } : {}
  const res = await api.get('/experiments', { params })
  return res.data
}

export async function fetchExperimentDetail(expId: string): Promise<ExperimentWithMetric> {
  const res = await api.get(`/experiments/${expId}`)
  return res.data
}

export async function compareExperiments(ids: string[]): Promise<ExperimentWithMetric[]> {
  const res = await api.get('/experiments/compare', { params: { ids: ids.join(',') } })
  return res.data
}

export async function fetchScatterData(x: string, y: string): Promise<ScatterPoint[]> {
  const res = await api.get('/experiments/scatter', { params: { x, y } })
  return res.data
}

export async function fetchRadarData(ids: string[]): Promise<RadarData[]> {
  const res = await api.get('/experiments/radar', { params: { ids: ids.join(',') } })
  return res.data
}

export async function fetchAblationData(): Promise<AblationResult[]> {
  const res = await api.get('/experiments/ablation')
  return res.data
}
