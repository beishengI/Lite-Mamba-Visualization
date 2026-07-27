import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export async function exportCSV(experimentIds: string[]): Promise<Blob> {
  const res = await api.get('/export/csv', {
    params: { experiment_ids: experimentIds.join(',') },
    responseType: 'blob',
  })
  return res.data
}

export async function exportLaTeX(experimentIds: string[]): Promise<string> {
  const res = await api.get('/export/latex', {
    params: { experiment_ids: experimentIds.join(',') },
  })
  return res.data
}

export async function exportMarkdown(experimentIds: string[]): Promise<Blob> {
  const res = await api.get('/export/markdown', {
    params: { experiment_ids: experimentIds.join(',') },
    responseType: 'blob',
  })
  return res.data
}

export async function exportPDF(experimentIds: string[]): Promise<Blob> {
  const res = await api.get('/export/pdf', {
    params: { experiment_ids: experimentIds.join(',') },
    responseType: 'blob',
  })
  return res.data
}
