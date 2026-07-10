import axios from 'axios'
import type { Case, SliceData } from '../types'

const api = axios.create({ baseURL: '/api' })

export async function fetchCases(split = 'test', page = 1, pageSize = 20): Promise<{ items: Case[]; total: number }> {
  const res = await api.get('/cases', { params: { split, page, page_size: pageSize } })
  return res.data
}

export async function fetchSlice(
  caseId: string,
  expId: string,
  plane = 'axial',
  index: number,
  modality?: string
): Promise<SliceData> {
  const res = await api.get(`/cases/${caseId}/slice`, {
    params: { exp_id: expId, plane, index, ...(modality ? { modality } : {}) },
  })
  return res.data
}
