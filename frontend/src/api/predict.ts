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

export interface DemoCase {
  name: string
  path: string
  size_mb: number
}

export interface DemoCasesResponse {
  count: number
  page: number
  page_size: number
  total_pages: number
  cases: DemoCase[]
}

export async function getDemoCases(
  keyword?: string,
  page: number = 1,
  pageSize: number = 50
): Promise<DemoCasesResponse> {
  const res = await api.get('/predict/demo-cases', {
    params: { ...(keyword ? { keyword } : {}), page, page_size: pageSize },
  })
  return res.data
}

// ===== 推理结果下载 =====

/** 下载分割标签图 (.nii.gz)，返回 Blob */
export async function downloadPredictionNii(id: string): Promise<Blob> {
  const res = await api.get(`/predict/result/${id}/download/nii`, {
    responseType: 'blob',
  })
  return res.data
}

/** 下载统计信息 (.csv)，返回 Blob */
export async function downloadPredictionStats(id: string): Promise<Blob> {
  const res = await api.get(`/predict/result/${id}/download/stats`, {
    responseType: 'blob',
  })
  return res.data
}

/** 下载单切片快照 (.png)，返回 Blob */
export async function downloadPredictionSnapshot(
  id: string,
  plane: string = 'axial',
  index?: number,
  modality: string = 't1c'
): Promise<Blob> {
  const res = await api.get(`/predict/result/${id}/download/snapshot`, {
    params: { plane, ...(index != null ? { index } : {}), modality },
    responseType: 'blob',
  })
  return res.data
}

/** 触发浏览器保存 Blob 为文件 */
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  // 释放 URL，避免内存泄漏
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
