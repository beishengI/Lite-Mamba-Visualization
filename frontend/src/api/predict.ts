import axios from 'axios'
import type { PredictionUploadResponse, PredictionStatusResponse, PredictionSliceResponse } from '../types'

const api = axios.create({ baseURL: '/api' })

export async function uploadSampleFile(file: File): Promise<PredictionUploadResponse> {
  const formData = new FormData()
  formData.append('file', file)
  const res = await api.post('/predict/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function getPredictionStatus(id: string): Promise<PredictionStatusResponse> {
  const res = await api.get(`/predict/status/${id}`)
  return res.data
}

export async function getPredictionSlice(
  id: string,
  plane: string = 'axial',
  index: number = 64,
  modality?: string
): Promise<PredictionSliceResponse> {
  const res = await api.get(`/predict/result/${id}/slice`, {
    params: { plane, index, ...(modality ? { modality } : {}) },
  })
  return res.data
}

export async function getDemoCases(): Promise<{ count: number; cases: any[] }> {
  const res = await api.get('/predict/demo-cases')
  return res.data
}
