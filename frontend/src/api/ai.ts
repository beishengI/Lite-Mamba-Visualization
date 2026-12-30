import axios from 'axios'

// AI 模型推理较慢（云端 35B MoE + 思考模式），单独设置长超时
const api = axios.create({ baseURL: '/api', timeout: 200000 })

// ===== 类型定义 =====

export interface AiServiceStatus {
  available: boolean
  model: string | null
  base_url: string
  error?: string
}

export interface AiHealthResponse {
  llm: AiServiceStatus
  embedding: AiServiceStatus
}

export interface InterpretSliceParams {
  prediction_id: string
  plane: string
  index?: number
  modality?: string
  question?: string
}

export interface AiUsage {
  prompt_tokens: number
  completion_tokens: number
  total_tokens: number
}

export interface InterpretSliceResponse {
  prediction_id: string
  plane: string
  index: number
  content: string
  usage?: AiUsage
  /** 被解读切片的快照图（PNG base64，不含 data: 前缀），供预览框展示 */
  image_base64?: string
  /** 该平面的总切片数，供翻页判断边界 */
  total_slices?: number
}

export interface AiChatMessage {
  role: 'system' | 'user' | 'assistant'
  content: string | Array<Record<string, unknown>>
}

export interface AiChatResponse {
  content: string
  usage?: AiUsage
}

// ===== SSE 流式消费工具 =====

/** SSE 事件回调集合 */
export interface SseCallbacks {
  /** 文本增量片段（event=delta） */
  onDelta?: (text: string) => void
  /** 元数据（event=meta，interpret-slice 专用） */
  onMeta?: (data: Record<string, unknown>) => void
  /** 流结束（event=done） */
  onDone?: () => void
  /** 错误（event=error） */
  onError?: (detail: string, statusCode?: number) => void
}

/**
 * 通用 SSE 流消费器：发起 POST 请求并解析 text/event-stream 响应
 * 使用 fetch + ReadableStream，因为 axios 不支持流式读取
 */
async function consumeSseStream(
  url: string,
  body: unknown,
  callbacks: SseCallbacks
): Promise<void> {
  const resp = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body as any),
  })

  if (!resp.ok) {
    const errText = await resp.text().catch(() => '')
    callbacks.onError?.(`HTTP ${resp.status}: ${errText.slice(0, 300)}`, resp.status)
    return
  }

  const reader = resp.body?.getReader()
  if (!reader) {
    callbacks.onError?.('响应体不可读')
    return
  }

  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // 按双换行拆分完整事件（SSE 事件之间以 \n\n 分隔）
      const parts = buffer.split('\n\n')
      // 最后一段可能不完整，留在 buffer
      buffer = parts.pop() ?? ''

      for (const part of parts) {
        if (!part.trim()) continue
        let eventType = 'message'
        let dataStr = ''
        for (const line of part.split('\n')) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            dataStr += line.slice(6)
          }
        }
        if (!dataStr) continue

        try {
          const data = JSON.parse(dataStr)
          if (eventType === 'delta') {
            callbacks.onDelta?.(data.text ?? '')
          } else if (eventType === 'meta') {
            callbacks.onMeta?.(data)
          } else if (eventType === 'done') {
            callbacks.onDone?.()
          } else if (eventType === 'error') {
            callbacks.onError?.(data.detail ?? '未知错误', data.status_code)
          }
        } catch {
          // JSON 解析失败，跳过
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}

// ===== API =====

/** 聚合查询两个模型服务（qwen4-35b-a3b / BGE-M3）的健康状态 */
export async function getAiHealth(): Promise<AiHealthResponse> {
  const res = await api.get('/ai/health', { timeout: 15000 })
  return res.data
}

/** AI 解读推理结果切片（非流式兼容，已废弃，建议用 interpretSliceStream） */
export async function interpretSlice(
  params: InterpretSliceParams
): Promise<InterpretSliceResponse> {
  const res = await api.post('/ai/interpret-slice', params)
  return res.data
}

/** AI 解读推理结果切片（流式 SSE）
 *  onMeta: 收到快照影像与切片元数据时回调
 *  onDelta: 每收到一段文本增量时回调
 *  onDone: 流结束时回调
 *  onError: 出错时回调
 */
export function interpretSliceStream(
  params: InterpretSliceParams,
  callbacks: SseCallbacks
): void {
  consumeSseStream('/api/ai/interpret-slice', params, callbacks)
}

/** 通用对话代理（非流式，保持兼容） */
export async function chatWithAi(
  messages: AiChatMessage[],
  temperature = 0.7,
  maxTokens = 1024
): Promise<AiChatResponse> {
  const res = await api.post('/ai/chat', {
    messages,
    temperature,
    max_tokens: maxTokens,
  })
  return res.data
}

/** 通用对话代理（流式 SSE）
 *  onDelta: 每收到一段文本增量时回调
 *  onDone: 流结束时回调
 *  onError: 出错时回调
 */
export function chatStream(
  messages: AiChatMessage[],
  callbacks: SseCallbacks,
  temperature = 0.7,
  maxTokens = 1024
): void {
  consumeSseStream('/api/ai/chat', {
    messages,
    temperature,
    max_tokens: maxTokens,
    stream: true,
  }, callbacks)
}

/** 文本转语音（qwen-audio-3.1-tts-flash）：返回 mp3 Blob，供朗读播放 */
export async function synthesizeSpeech(text: string, voice?: string): Promise<Blob> {
  const res = await api.post('/ai/tts', { text, voice }, { responseType: 'blob', timeout: 120000 })
  return res.data as Blob
}

export interface AiAsrResponse {
  text: string
  duration_ms: number
  model: string
}

/** 语音识别（qwen-audio-3.1-asr-flash）：上传 wav 音频 → 中文转写文本 */
export async function transcribeAudio(blob: Blob, filename = 'voice.wav'): Promise<AiAsrResponse> {
  const form = new FormData()
  form.append('file', blob, filename)
  const res = await api.post('/ai/asr', form, { timeout: 90000 })
  return res.data
}

/** 文本向量化代理（BGE-M3） */
export async function embedTexts(
  input: string | string[]
): Promise<{ data: Array<{ embedding: number[]; index: number }>; model: string }> {
  const res = await api.post('/ai/embeddings', { input })
  return res.data
}

// ===== 实验记录语义检索 =====

export interface ExperimentSearchItem {
  exp_id: string
  model_name: string
  exp_group: string
  score: number
  summary: string
  dice_avg: number | null
  hd95_avg: number | null
  params_m: number | null
}

export interface ExperimentSearchResponse {
  query: string
  items: ExperimentSearchItem[]
}

/** 基于 BGE-M3 的实验记录语义检索：自然语言描述 → 最相关实验 */
export async function searchExperiments(
  query: string,
  topK = 5
): Promise<ExperimentSearchResponse> {
  const res = await api.post(
    '/ai/search-experiments',
    { query, top_k: topK },
    { timeout: 60000 }
  )
  return res.data
}
