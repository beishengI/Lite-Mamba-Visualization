import axios from 'axios'

// AI 模型推理较慢（32B LLM），单独设置长超时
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
}

export interface AiChatMessage {
  role: 'system' | 'user' | 'assistant'
  content: string | Array<Record<string, unknown>>
}

export interface AiChatResponse {
  content: string
  usage?: AiUsage
}

// ===== API =====

/** 聚合查询两个模型服务（Qwen3-VL / BGE-M3）的健康状态 */
export async function getAiHealth(): Promise<AiHealthResponse> {
  const res = await api.get('/ai/health', { timeout: 15000 })
  return res.data
}

/** AI 解读推理结果切片（后端渲染快照并调用 Qwen3-VL） */
export async function interpretSlice(
  params: InterpretSliceParams
): Promise<InterpretSliceResponse> {
  const res = await api.post('/ai/interpret-slice', params)
  return res.data
}

/** 通用对话代理（OpenAI 兼容 messages，支持 base64 图像） */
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
