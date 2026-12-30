<!--
  AI 切片解读对话框（预览 + 翻页 + 追问 + 双模型对比）
  三种模式：
  1. 后端快照模式：传 predictionId，走 /api/ai/interpret-slice，响应回传影像供预览、支持翻页
  2. 截图直传模式：传 imageDataUrl（如 Viewer3D 画布快照），走 /api/ai/chat；
     可选传 fetchSliceImage 提供器以支持弹窗内切换其它切片继续解读
  3. 对比模式：传 compareDataUrls（L/R 两张截图），同一切片双模型分割结果对比解读；
     可选传 fetchCompareImage 提供器以支持切换其它切片
-->
<template>
  <el-dialog
    v-model="visible"
    :title="isCompare ? 'AI 对比解读' : 'AI 解读切片'"
    width="880px"
    align-center
    destroy-on-close
    @open="fetchInterpretation"
  >
    <div class="ai-meta">
      <span>{{ metaLabel }}</span>
      <span v-if="result?.usage" class="ai-tokens">
        tokens: {{ result.usage.total_tokens }}
      </span>
    </div>

    <div class="ai-body">
      <!-- 左栏：解读影像预览框（含翻页） -->
      <div class="ai-preview-col">
        <!-- 对比模式：并排两图 -->
        <template v-if="isCompare">
          <div
            v-for="side in (['left', 'right'] as const)"
            :key="side"
            class="ai-preview"
          >
            <span class="ai-preview-tag">{{ side === "left" ? "L" : "R" }}</span>
            <img
              v-if="activeCompare?.[side]"
              :src="activeCompare[side]"
              :alt="activeCompareLabels?.[side] || side"
            />
          </div>
        </template>
        <!-- 单图模式 -->
        <div v-else class="ai-preview">
          <img v-if="previewSrc" :src="previewSrc" alt="被解读的切片" />
          <div v-else class="ai-preview-empty">
            <el-icon v-if="loading" class="is-loading" :size="20">
              <Loading />
            </el-icon>
            <span v-else>影像加载中…</span>
          </div>
        </div>
        <p v-if="activeCompareLabels" class="ai-preview-caption">
          L: {{ activeCompareLabels.left }} ｜ R: {{ activeCompareLabels.right }}
        </p>

        <!-- 翻页（模式一：已知总切片数；模式二/三：父组件提供切片切换提供器） -->
        <div v-if="canPaginate" class="ai-pager">
          <button
            class="ai-pager-btn"
            :disabled="loading || asking || currentIndex <= 0"
            @click="paginate(-1)"
          >
            ← 上一张
          </button>
          <span class="ai-pager-pos">{{ currentIndex + 1 }} / {{ totalSlices }}</span>
          <button
            class="ai-pager-btn"
            :disabled="loading || asking || currentIndex >= (totalSlices ?? 1) - 1"
            @click="paginate(1)"
          >
            下一张 →
          </button>
        </div>
      </div>

      <!-- 右栏：解读结果 + 追问（整体纵向滚动，可上滚查看既往对话） -->
      <div ref="resultColRef" class="ai-result-col">
        <!-- 加载中（尚未收到任何结果） -->
        <div v-if="loading && !result" class="ai-loading">
          <el-icon class="is-loading" :size="22"><Loading /></el-icon>
          <div class="ai-loading-text">
            <p>正在解读切片</p>
            <p class="ai-loading-sub">qwen4-35b-a3b 通常数秒内返回，思考模式稍慢，请稍候</p>
          </div>
        </div>

        <!-- 失败 -->
        <div v-else-if="error && !result" class="ai-error-box">
          <div class="ai-error-text">
            <strong>解读失败</strong>
            <p>{{ error }}</p>
          </div>
        </div>

        <template v-else-if="result">
          <!-- AI 解读内容（Markdown 渲染 + 流式逐字） -->
          <div class="ai-content-card">
            <div class="ai-content-header">
              <span class="ai-content-label">AI 解读</span>
              <div class="ai-content-header-right">
                <span v-if="loading" class="ai-content-status">生成中…</span>
                <button
                  v-else-if="result.content"
                  class="ai-tts-btn"
                  :disabled="ttsLoading"
                  :title="ttsPlaying ? '停止朗读' : '朗读解读内容'"
                  @click="toggleTts"
                >
                  <el-icon :size="12">
                    <component :is="ttsLoading ? 'Loading' : (ttsPlaying ? 'VideoPause' : 'VideoPlay')" />
                  </el-icon>
                  <span>{{ ttsLoading ? "合成中" : ttsPlaying ? "停止" : "朗读" }}</span>
                </button>
              </div>
            </div>
            <div
              class="ai-content-body md-render"
              v-html="loading ? withStreamingCursor(renderedContent) : renderedContent"
            ></div>
          </div>

          <!-- 追问历史（对话气泡） -->
          <div v-if="followUps.length" class="ai-followups">
            <div
              v-for="(m, i) in followUps"
              :key="i"
              class="ai-bubble"
              :class="m.role"
            >
              <div class="ai-bubble-body">
                <span class="ai-bubble-role">{{ m.role === 'user' ? '我的追问' : 'AI 回复' }}</span>
                <div
                  class="ai-bubble-text md-render"
                  v-html="renderFollowupContent(m.content, m.role === 'assistant' && isAssistantStreaming && i === followUps.length - 1)"
                ></div>
              </div>
            </div>
          </div>

          <!-- 追问输入区（文字 + 语音输入并存） -->
          <div class="ai-ask-area">
            <el-input
              v-model="followQuestion"
              size="small"
              placeholder="打字或点麦克风语音提问，如：增强区域的边界是否完整？"
              :disabled="asking || loading || recording"
              @keyup.enter="sendFollowUp"
              class="ai-ask-input"
            />
            <button
              class="ai-mic-btn"
              :class="{ recording, busy: transcribing }"
              :disabled="asking || loading || transcribing"
              :title="recording ? '点击结束录音' : transcribing ? '识别中…' : '语音输入'"
              @click="toggleVoiceInput"
            >
              <el-icon :size="14">
                <component :is="transcribing ? 'Loading' : (recording ? 'VideoPause' : 'Microphone')" />
              </el-icon>
              <span v-if="recording">转写 {{ recordSeconds }}s</span>
              <span v-else-if="transcribing">收尾中</span>
            </button>
            <button
              class="ai-send-btn"
              :class="{ disabled: asking || loading || recording || !followQuestion.trim() }"
              :disabled="asking || loading || recording || !followQuestion.trim()"
              @click="sendFollowUp"
            >
              <el-icon :size="14">
                <component :is="asking ? 'Loading' : 'Promotion'" />
              </el-icon>
              <span>{{ asking ? "思考中" : "追问" }}</span>
            </button>
          </div>
          <p v-if="voiceError || followError" class="ai-voice-error">{{ voiceError || followError }}</p>
          <p v-else-if="recording" class="ai-voice-hint">正在实时转写，文字将随说话实时出现在输入框；最长 60 秒，再次点击麦克风结束</p>
        </template>
      </div>
    </div>

    <template #footer>
      <button class="ai-btn ghost" @click="visible = false">关闭</button>
      <button
        class="ai-btn primary"
        :disabled="loading || asking"
        @click="fetchInterpretation"
      >
        <el-icon :size="14">
          <component :is="loading ? 'Loading' : 'RefreshRight'" />
        </el-icon>
        <span>{{ loading ? "解读中" : "重新解读" }}</span>
      </button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch, onBeforeUnmount, nextTick } from "vue";
import { Loading } from "@element-plus/icons-vue";
import { interpretSliceStream, chatStream, synthesizeSpeech } from "../../api/ai";
import { startStreamingVoice, isVoiceInputSupported, type StreamingVoiceSession } from "../../utils/voiceRecorder";
import type {
  AiChatMessage,
  InterpretSliceResponse,
} from "../../api/ai";

// ===== 轻量 Markdown 渲染（粗体 / 列表 / 段落）=====
function renderMarkdown(raw: string): string {
  if (!raw) return "";
  const lines = raw.split("\n");
  const out: string[] = [];
  let inList = false;

  const fmt = (t: string) =>
    t.replace(/\*\*(.+?)\*\*/g, '<strong class="md-bold">$1</strong>');

  for (const rawLine of lines) {
    const line = rawLine.trimEnd();
    if (/^[-*]\s+/.test(line)) {
      if (!inList) { out.push('<ul class="md-list">'); inList = true; }
      out.push(`<li>${fmt(line.replace(/^[-*]\s+/, ""))}</li>`);
    } else {
      if (inList) { out.push("</ul>"); inList = false; }
      if (line.trim() === "") { out.push(""); }
      else { out.push(`<p>${fmt(line)}</p>`); }
    }
  }
  if (inList) out.push("</ul>");
  return out.join("\n");
}

const props = defineProps<{
  modelValue: boolean;
  /** 模式一：后端渲染快照（推理模块） */
  predictionId?: string;
  plane?: string;
  index?: number;
  modality?: string;
  /** 模式二：前端直接传入截图（如 Viewer3D 画布快照） */
  imageDataUrl?: string;
  /** 模式二的上下文描述（显示在头部） */
  contextLabel?: string;
  /** 模式三：双模型对比解读（优先于模式二） */
  compareDataUrls?: { left: string; right: string };
  compareLabels?: { left: string; right: string };
  /** 模式二/三：打开时已知的总切片数（供翻页器显示） */
  sliceTotal?: number;
  /** 模式二切片切换提供器：返回指定索引的叠加合成图与总切片数 */
  fetchSliceImage?: (index: number) => Promise<{ src: string; total: number }>;
  /** 模式三切片切换提供器：返回指定索引的 L/R 两张叠加合成图与总切片数 */
  fetchCompareImage?: (
    index: number
  ) => Promise<{
    left: string;
    right: string;
    total: number;
    labels?: { left: string; right: string };
  }>;
}>();

const emit = defineEmits<{
  (e: "update:modelValue", v: boolean): void;
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (v: boolean) => emit("update:modelValue", v),
});

const isCompare = computed(() => !!props.compareDataUrls);

const PLANE_LABELS: Record<string, string> = {
  axial: "横断面",
  sagittal: "矢状面",
  coronal: "冠状面",
};

// ===== 状态 =====
const loading = ref(false);
const asking = ref(false);
const error = ref("");
const result = ref<InterpretSliceResponse | null>(null);
/** 本地切片索引（翻页可变），初始取 props */
const currentIndex = ref(props.index ?? 0);
const totalSlices = ref<number | null>(null);
/** 模式二/三的当前生效图像（切换切片时更新；每次打开弹窗用 props 重新同步） */
const activeSrc = ref(props.imageDataUrl || "");
const activeCompare = ref<{ left: string; right: string } | null>(
  props.compareDataUrls ?? null
);
const activeCompareLabels = ref<{ left: string; right: string } | null>(
  props.compareLabels ?? null
);
const followUps = ref<{ role: "user" | "assistant"; content: string }[]>([]);
const followQuestion = ref("");
const resultColRef = ref<HTMLElement | null>(null);
let seq = 0;

/** 右栏是否已接近底部（流式输出时仅在用户未上翻时自动跟随） */
function isNearBottom(): boolean {
  const el = resultColRef.value;
  if (!el) return true;
  return el.scrollHeight - el.scrollTop - el.clientHeight < 80;
}

/** 滚动到右栏底部（新消息/新回复时） */
function scrollResultToBottom() {
  nextTick(() => {
    const el = resultColRef.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

// ===== 语音朗读（TTS：qwen-audio-3.1-tts-flash）=====
const ttsLoading = ref(false);
const ttsPlaying = ref(false);
let ttsAudio: HTMLAudioElement | null = null;
let ttsUrl: string | null = null;

function stopTts() {
  if (ttsAudio) {
    ttsAudio.pause();
    ttsAudio.src = "";
    ttsAudio = null;
  }
  if (ttsUrl) {
    URL.revokeObjectURL(ttsUrl);
    ttsUrl = null;
  }
  ttsPlaying.value = false;
}

async function toggleTts() {
  if (ttsPlaying.value) {
    stopTts();
    return;
  }
  const text = result.value?.content?.replace(/[*#`>]/g, "").trim();
  if (!text || ttsLoading.value) return;
  ttsLoading.value = true;
  try {
    const blob = await synthesizeSpeech(text);
    stopTts();
    ttsUrl = URL.createObjectURL(blob);
    ttsAudio = new Audio(ttsUrl);
    ttsAudio.onended = () => { ttsPlaying.value = false; };
    ttsAudio.onerror = () => { ttsPlaying.value = false; };
    ttsPlaying.value = true;
    await ttsAudio.play();
  } catch (e: any) {
    error.value = "语音朗读失败：" + (e?.message || "请稍后重试");
  } finally {
    ttsLoading.value = false;
  }
}

// ===== 语音输入（实时流式：边说边转写，文字实时回填输入框）=====
const recording = ref(false);
const transcribing = ref(false);
const recordSeconds = ref(0);
const voiceError = ref("");
const followError = ref("");
let voiceSession: StreamingVoiceSession | null = null;
let recordTimer: number | null = null;
let voiceBaseText = "";

function clearRecordTimer() {
  if (recordTimer !== null) {
    window.clearInterval(recordTimer);
    recordTimer = null;
  }
}

/** 取消录音（关闭弹窗/卸载时调用） */
function cancelVoiceInput() {
  clearRecordTimer();
  if (voiceSession) {
    try { voiceSession.cancel(); } catch { /* noop */ }
    voiceSession = null;
  }
  recording.value = false;
  transcribing.value = false;
}

/** 把实时识别文本合并到输入框（保留开始录音前已有的文字） */
function applyVoiceText(text: string) {
  const clean = (text || "").trim();
  if (!clean) return;
  followQuestion.value = voiceBaseText ? `${voiceBaseText} ${clean}` : clean;
}

async function toggleVoiceInput() {
  if (transcribing.value) return;
  if (recording.value) {
    await finishVoiceInput();
    return;
  }
  voiceError.value = "";
  if (!isVoiceInputSupported()) {
    voiceError.value = "当前浏览器不支持麦克风录音，请使用 Chrome / Edge 并允许麦克风权限";
    return;
  }
  voiceBaseText = followQuestion.value.trim();
  try {
    voiceSession = await startStreamingVoice({
      onPartial: (text) => applyVoiceText(text),
      onDone: (text) => applyVoiceText(text),
      onError: (msg) => { voiceError.value = "实时识别失败：" + msg; },
    });
    recording.value = true;
    recordSeconds.value = 0;
    recordTimer = window.setInterval(() => {
      recordSeconds.value += 1;
      if (recordSeconds.value >= 60) finishVoiceInput();
    }, 1000);
  } catch (e: any) {
    voiceSession = null;
    recording.value = false;
    voiceError.value = "无法启动语音输入：" + (e?.message || "请检查浏览器麦克风权限");
  }
}

async function finishVoiceInput() {
  if (!voiceSession) return;
  const session = voiceSession;
  voiceSession = null;
  clearRecordTimer();
  recording.value = false;
  transcribing.value = true;
  try {
    const finalText = await session.stop();
    const clean = (finalText || "").trim();
    if (clean) {
      applyVoiceText(clean);
    } else if (!followQuestion.value.trim()) {
      voiceError.value = "未识别到有效语音，请重试";
    }
  } catch (e: any) {
    voiceError.value = "语音识别失败：" + (e?.message || "请稍后重试");
  } finally {
    transcribing.value = false;
  }
}

onBeforeUnmount(() => {
  stopTts();
  cancelVoiceInput();
});

// 弹窗每次打开时同步本地图像状态（截图来源可能已变化，组件在多次打开间复用）
watch(visible, (v) => {
  if (!v) { stopTts(); cancelVoiceInput(); return; }
  activeSrc.value = props.imageDataUrl || "";
  activeCompare.value = props.compareDataUrls ?? null;
  activeCompareLabels.value = props.compareLabels ?? null;
  currentIndex.value = props.index ?? 0;
  if (props.fetchSliceImage || props.fetchCompareImage) {
    totalSlices.value = props.sliceTotal ?? null;
  }
});

const canPaginate = computed(() => {
  if (isCompare.value) {
    return !!props.fetchCompareImage && (totalSlices.value ?? 0) > 1;
  }
  if (props.imageDataUrl) {
    return !!props.fetchSliceImage && (totalSlices.value ?? 0) > 1;
  }
  return totalSlices.value != null && totalSlices.value > 1;
});

/** 追问列表中最后一条 AI 回复是否正在流式生成 */
const isAssistantStreaming = computed(() => {
  if (!asking.value || !followUps.value.length) return false;
  return followUps.value[followUps.value.length - 1].role === "assistant";
});

/** 渲染后的 AI 解读内容（Markdown → HTML） */
const renderedContent = computed(() => renderMarkdown(result.value?.content ?? ""));

/** 把流式光标插入到最后一个文本块内部（段落/列表项末尾），避免另起一行 */
function withStreamingCursor(html: string): string {
  if (!html) return '<span class="ai-streaming-cursor">▌</span>';
  const cursor = '<span class="ai-streaming-cursor">▌</span>';
  const idxP = html.lastIndexOf("</p>");
  const idxLi = html.lastIndexOf("</li>");
  const idx = Math.max(idxP, idxLi);
  if (idx === -1) return html + cursor;
  return html.slice(0, idx) + cursor + html.slice(idx);
}

/** 渲染后的追问消息内容；streaming 时把光标贴在文字末尾 */
function renderFollowupContent(content: string, streaming = false): string {
  const html = renderMarkdown(content);
  return streaming ? withStreamingCursor(html) : html;
}

const previewSrc = computed(() => {
  if (result.value?.image_base64) {
    return `data:image/png;base64,${result.value.image_base64}`;
  }
  return activeSrc.value;
});

const metaLabel = computed(() => {
  const pos =
    totalSlices.value != null
      ? `切片 #${currentIndex.value + 1}/${totalSlices.value}`
      : `切片 #${currentIndex.value + 1}`;
  if (isCompare.value) {
    return totalSlices.value != null
      ? `同一切片 · 双模型分割结果对比 · ${pos}`
      : "同一切片 · 双模型分割结果对比";
  }
  if (props.imageDataUrl) {
    const base = props.contextLabel || "对比视图当前切片";
    return props.fetchSliceImage ? `${base} · ${pos}` : base;
  }
  const plane = PLANE_LABELS[props.plane || ""] || props.plane || "";
  return `${plane} · ${pos} · ${props.modality || "t1c"}`;
});

// ===== 系统提示词 =====
// 单图解读（与后端 interpret-slice 的 _INTERPRET_SYSTEM_PROMPT 保持一致）
const IMAGE_SYSTEM_PROMPT =
  "你是一名神经影像分析助手，正在协助查看脑肿瘤分割实验结果。" +
  "图片为脑部 MRI 切片，上面叠加了模型预测的分割结果，颜色含义如下：" +
  "红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，" +
  "蓝色 = 增强肿瘤 (Enhancing Tumor)。" +
  "请用中文给出专业但易懂的解读：描述影像所见、各分割区域的分布特征，" +
  "并对分割结果的合理性给出简要评估。回答控制在 300 字以内。";

// 双模型对比解读
const COMPARE_SYSTEM_PROMPT =
  "你是一名神经影像分析助手，正在对比两个脑肿瘤分割模型在同一 MRI 切片上的预测结果。" +
  "第一张图为左侧模型 (L) 的分割叠加，第二张图为右侧模型 (R) 的分割叠加，" +
  "颜色含义均为：红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，" +
  "蓝色 = 增强肿瘤 (Enhancing Tumor)。" +
  "请用中文对比分析：1) 两者在肿瘤范围上的一致性与主要差异（各区域分别说明）；" +
  "2) 结合影像判断哪个模型的分割更合理，并简述理由。回答控制在 400 字以内。";

const DEFAULT_QUESTION = "请解读这张脑肿瘤 MRI 切片及其分割叠加结果。";
const COMPARE_QUESTION = "请对比分析这两张切片上两个模型的分割结果。";

/** 构建首轮多模态用户消息（图片 + 默认提问） */
function buildFirstUserMessage(): AiChatMessage {
  if (isCompare.value) {
    return {
      role: "user",
      content: [
        { type: "image", image_url: activeCompare.value!.left },
        { type: "image", image_url: activeCompare.value!.right },
        { type: "text", text: COMPARE_QUESTION },
      ],
    };
  }
  // 模式一（后端快照）没有 activeSrc，首轮图片在 result.image_base64 中；
  // 若仍取 activeSrc 会得到空字符串，上游会以 400 拒绝整段对话，追问随之失败。
  return {
    role: "user",
    content: [
      { type: "image", image_url: previewSrc.value },
      { type: "text", text: DEFAULT_QUESTION },
    ],
  };
}

function systemPrompt(): string {
  return isCompare.value ? COMPARE_SYSTEM_PROMPT : IMAGE_SYSTEM_PROMPT;
}

function resetConversation() {
  followUps.value = [];
  followQuestion.value = "";
  followError.value = "";
}

// ===== 首次解读（流式）=====
async function fetchInterpretation() {
  if (loading.value) return;
  const mySeq = ++seq;
  loading.value = true;
  error.value = "";
  result.value = null;
  resetConversation();
  stopTts();

  const onDone = () => {
    if (mySeq === seq) loading.value = false;
  };
  const onError = (detail: string) => {
    if (mySeq !== seq) return;
    error.value = detail;
    loading.value = false;
  };
  const onDelta = (text: string) => {
    if (mySeq !== seq || !result.value) return;
    result.value.content += text;
  };

  try {
    if (isCompare.value || props.imageDataUrl) {
      // 模式二/三：前端截图 → chat 流式代理
      result.value = {
        prediction_id: "",
        plane: props.plane || "",
        index: currentIndex.value,
        content: "",
      };
      chatStream(
        [
          { role: "system", content: systemPrompt() },
          buildFirstUserMessage(),
        ],
        { onDelta, onDone, onError },
        0.3,
        1024
      );
    } else {
      // 模式一：后端渲染快照（流式解读，回传影像与总切片数）
      if (!props.predictionId) {
        error.value = "缺少 prediction_id 或截图数据";
        loading.value = false;
        return;
      }
      interpretSliceStream(
        {
          prediction_id: props.predictionId,
          plane: props.plane || "axial",
          index: currentIndex.value,
          modality: props.modality || "t1c",
        },
        {
          onMeta: (meta) => {
            if (mySeq !== seq) return;
            currentIndex.value = meta.index as number;
            totalSlices.value = (meta.total_slices as number) ?? null;
            result.value = {
              prediction_id: meta.prediction_id as string ?? "",
              plane: meta.plane as string ?? "",
              index: meta.index as number ?? 0,
              content: "",
              image_base64: meta.image_base64 as string,
              total_slices: meta.total_slices as number | undefined,
            };
          },
          onDelta,
          onDone,
          onError,
        }
      );
    }
  } catch (e: any) {
    if (mySeq !== seq) return;
    const detail =
      e?.message || "未知错误，请稍后重试";
    error.value = typeof detail === "string" ? detail : JSON.stringify(detail);
    loading.value = false;
  }
}

// ===== 切片翻页（模式一走后端快照；模式二/三经父组件图像提供器） =====
async function paginate(delta: number) {
  if (totalSlices.value == null || loading.value || asking.value) return;
  const next = currentIndex.value + delta;
  if (next < 0 || next >= totalSlices.value) return;
  if (props.fetchSliceImage || props.fetchCompareImage) {
    await switchImageTo(next);
    return;
  }
  currentIndex.value = next;
  fetchInterpretation();
}

/** 截图模式切换图像：向提供器取目标切片合成图，随后重新解读（重置会话） */
async function switchImageTo(index: number) {
  loading.value = true;
  error.value = "";
  try {
    if (isCompare.value && props.fetchCompareImage) {
      const res = await props.fetchCompareImage(index);
      currentIndex.value = index;
      totalSlices.value = res.total;
      activeCompare.value = { left: res.left, right: res.right };
      if (res.labels) activeCompareLabels.value = res.labels;
    } else if (props.fetchSliceImage) {
      const res = await props.fetchSliceImage(index);
      currentIndex.value = index;
      totalSlices.value = res.total;
      activeSrc.value = res.src;
    } else {
      loading.value = false;
      return;
    }
  } catch (e: any) {
    error.value = e?.message || "切片加载失败，请重试";
    loading.value = false;
    return;
  }
  loading.value = false;
  fetchInterpretation();
}

// ===== 追问（流式）=====
async function sendFollowUp() {
  const q = followQuestion.value.trim();
  if (!q || asking.value || !result.value) return;
  asking.value = true;
  followError.value = "";

  // 组装完整上下文：系统提示 + 首轮图问 + 首次解读 + 既有追问轮次 + 新问题
  const messages: AiChatMessage[] = [
    { role: "system", content: systemPrompt() },
    buildFirstUserMessage(),
    { role: "assistant", content: result.value.content },
  ];
  for (const m of followUps.value) {
    messages.push({ role: m.role, content: m.content });
  }
  messages.push({ role: "user", content: q });

  followUps.value.push({ role: "user", content: q });
  // 预置空的 AI 回复气泡，流式逐字填充
  followUps.value.push({ role: "assistant", content: "" });
  followQuestion.value = "";
  scrollResultToBottom();

  chatStream(messages, {
    onDelta: (text: string) => {
      const stick = isNearBottom();
      const last = followUps.value[followUps.value.length - 1];
      if (last && last.role === "assistant") {
        last.content += text;
      }
      if (stick) scrollResultToBottom();
    },
    onDone: () => {
      asking.value = false;
    },
    onError: (detail: string) => {
      // 追问失败：移除刚加入的用户气泡和空的 AI 气泡，恢复输入框内容并原地报错
      followUps.value.splice(followUps.value.length - 2, 2);
      followQuestion.value = q;
      followError.value = detail;
      asking.value = false;
    },
  }, 0.3, 1024);
}
</script>

<style scoped>
/* ===== 元信息栏 ===== */
.ai-meta {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
  margin-bottom: var(--sp-3);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.ai-tokens {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  background: var(--surface-sunk);
  padding: 1px 8px;
  border-radius: var(--r-pill);
}

/* ===== 主体布局（左右栏发丝分隔，避免内容粘连） ===== */
.ai-body {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
}

/* ===== 左栏：影像预览（独立卡片，随内容自适应高度，不被右侧长回复拉伸） ===== */
.ai-preview-col {
  flex: none;
  align-self: flex-start;
  width: 264px;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  background: var(--surface);
}

.ai-preview {
  position: relative;
  background: #0e1116;
  border-radius: var(--r-subtle);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 160px;
}

.ai-preview img {
  display: block;
  width: 100%;
  height: auto;
  max-height: 300px;
  object-fit: contain;
}

.ai-preview-tag {
  position: absolute;
  top: var(--sp-2);
  left: var(--sp-2);
  padding: 0 6px;
  background: rgba(0, 0, 0, 0.72);
  color: #fff;
  border-radius: var(--r-subtle);
  font-size: var(--fs-micro);
  font-weight: 600;
  line-height: 18px;
  z-index: 1;
}

.ai-preview-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-8) 0;
  color: var(--ink-5);
  font-size: var(--fs-meta);
}

.ai-preview-caption {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  margin: 0;
  text-align: center;
  line-height: 1.5;
}

.ai-pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2);
  margin-top: var(--sp-1);
}

.ai-pager-btn {
  flex: 1;
  padding: 4px 8px;
  font-size: var(--fs-micro);
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-subtle);
  background: var(--surface);
  color: var(--ink-3);
  cursor: pointer;
  transition: color var(--t-fast), border-color var(--t-fast);
}

.ai-pager-btn:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent);
}

.ai-pager-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.ai-pager-pos {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  white-space: nowrap;
}

/* ===== 右栏：解读结果与追问 ===== */
.ai-result-col {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  max-height: 68vh;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: var(--sp-3);
  background: var(--paper);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
}

.ai-result-col::-webkit-scrollbar {
  width: 4px;
}

.ai-result-col::-webkit-scrollbar-thumb {
  background: var(--ink-5);
  border-radius: 2px;
}

/* ===== 加载态 ===== */
.ai-loading {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-8) var(--sp-3);
  color: var(--accent-ink);
}

.ai-loading-text p {
  margin: 0;
  font-size: var(--fs-body);
  line-height: var(--lh-normal);
  color: var(--ink-2);
}

.ai-loading-sub {
  color: var(--ink-4) !important;
  font-size: var(--fs-micro) !important;
  margin-top: 2px !important;
}

/* ===== 错误态 ===== */
.ai-error-box {
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--signal-neg);
  border-left-width: 3px;
  border-radius: var(--r-subtle);
}

.ai-error-text {
  font-size: var(--fs-meta);
  color: var(--signal-neg);
  line-height: var(--lh-normal);
}

.ai-error-text strong {
  display: block;
  margin-bottom: 2px;
  font-size: var(--fs-body);
}

.ai-error-text p {
  margin: 0;
}

/* ===== AI 内容卡片 ===== */
.ai-content-card {
  flex: none;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
}

.ai-content-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--sp-2) var(--sp-3);
  background: var(--surface-sunk);
  border-bottom: 1px solid var(--rule);
}

.ai-content-header-right {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.ai-tts-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  font-size: var(--fs-micro);
  color: var(--accent-ink);
  background: transparent;
  border: 1px solid var(--rule);
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease;
}

.ai-tts-btn:hover:not(:disabled) {
  background: var(--surface-raise, rgba(0, 0, 0, 0.04));
  border-color: var(--accent-ink);
}

.ai-tts-btn:disabled {
  opacity: 0.6;
  cursor: default;
}

.ai-content-label {
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--ink-3);
  letter-spacing: var(--ls-caps);
}

.ai-content-status {
  font-size: var(--fs-micro);
  color: var(--accent-ink);
}

.ai-content-body {
  padding: var(--sp-3);
  font-size: var(--fs-body);
  line-height: var(--lh-loose);
  color: var(--ink-2);
  min-height: 48px;
  /* 长解读内容在卡片内部滚动，避免撑破弹窗或被截断 */
  max-height: 42vh;
  overflow-y: auto;
}

.ai-content-body::-webkit-scrollbar {
  width: 4px;
}

.ai-content-body::-webkit-scrollbar-thumb {
  background: var(--ink-5);
  border-radius: 2px;
}

/* ===== Markdown 渲染样式 ===== */
.md-render :deep(p) {
  margin: 0 0 var(--sp-2) 0;
  line-height: var(--lh-loose);
}

.md-render :deep(p:last-child) {
  margin-bottom: 0;
}

.md-render :deep(.md-bold) {
  color: var(--ink-1);
  font-weight: 600;
}

.md-render :deep(.md-list) {
  margin: var(--sp-2) 0;
  padding-left: 0;
  list-style: none;
}

.md-render :deep(.md-list li) {
  position: relative;
  padding-left: var(--sp-4);
  margin-bottom: var(--sp-1);
  line-height: var(--lh-normal);
  color: var(--ink-2);
}

.md-render :deep(.md-list li::before) {
  content: '';
  position: absolute;
  left: var(--sp-1);
  top: 8px;
  width: 4px;
  height: 4px;
  border-radius: var(--r-pill);
  background: var(--accent);
}

/* ===== 流式光标 ===== */
.ai-streaming-cursor {
  display: inline-block;
  color: var(--accent);
  animation: ai-blink 0.8s step-end infinite;
  margin-left: 1px;
  font-weight: 600;
  font-size: var(--fs-body);
}

@keyframes ai-blink {
  50% { opacity: 0; }
}

/* ===== 追问气泡 ===== */
.ai-followups {
  flex: none;
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}

.ai-bubble {
  display: flex;
}

.ai-bubble.user {
  justify-content: flex-end;
}

.ai-bubble-body {
  max-width: 92%;
  min-width: 0;
}

.ai-bubble-role {
  display: block;
  font-size: var(--fs-micro);
  font-weight: 500;
  color: var(--ink-4);
  margin-bottom: 2px;
  letter-spacing: var(--ls-meta);
}

.ai-bubble-text {
  font-size: var(--fs-meta);
  line-height: var(--lh-normal);
  color: var(--ink-2);
  padding: var(--sp-2) var(--sp-3);
  border-radius: var(--r-subtle);
  /* 气泡不再单独滚动：整列统一滚动，保证可上滚查看既往对话 */
  white-space: normal;
  word-break: break-word;
}

.ai-bubble.user .ai-bubble-text {
  background: var(--accent-soft);
  border: 1px solid var(--rule);
}

.ai-bubble.assistant .ai-bubble-text {
  background: var(--surface);
  border: 1px solid var(--rule);
}

/* ===== 追问输入区 ===== */
.ai-ask-area {
  display: flex;
  gap: var(--sp-2);
  align-items: center;
  margin-top: var(--sp-1);
  /* 输入区吸底，上滚历史时仍可随时提问 */
  position: sticky;
  bottom: 0;
  z-index: 2;
  padding: 8px 0 2px;
  background: var(--paper);
}

.ai-ask-area :deep(.el-input) {
  flex: 1;
}

.ai-send-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 14px;
  font-size: var(--fs-meta);
  font-weight: 500;
  border-radius: var(--r-subtle);
  border: 1px solid var(--accent);
  background: var(--accent);
  color: #fff;
  cursor: pointer;
  transition: background var(--t-fast), border-color var(--t-fast);
  white-space: nowrap;
  flex-shrink: 0;
}

.ai-send-btn:hover:not(.disabled) {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
}

.ai-send-btn.disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ===== 语音输入按钮 ===== */
.ai-mic-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  font-size: var(--fs-meta);
  font-weight: 500;
  border-radius: var(--r-subtle);
  border: 1px solid var(--rule);
  background: var(--surface);
  color: var(--ink-2);
  cursor: pointer;
  transition: background var(--t-fast), border-color var(--t-fast), color var(--t-fast);
}

.ai-mic-btn:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent-ink);
}

.ai-mic-btn.recording {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
  animation: mic-pulse 1.2s ease-in-out infinite;
}

.ai-mic-btn.busy,
.ai-mic-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@keyframes mic-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(0, 0, 0, 0.18); }
  50% { box-shadow: 0 0 0 4px rgba(0, 0, 0, 0.06); }
}

.ai-voice-error {
  margin: 6px 2px 0;
  font-size: var(--fs-micro);
  color: #b0341e;
  line-height: 1.5;
}

.ai-voice-hint {
  margin: 6px 2px 0;
  font-size: var(--fs-micro);
  color: var(--ink-3);
  line-height: 1.5;
}

/* ===== 底部按钮 ===== */
.ai-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  font-size: var(--fs-meta);
  font-weight: 500;
  border-radius: var(--r-subtle);
  cursor: pointer;
  transition: background var(--t-fast), color var(--t-fast), border-color var(--t-fast);
  white-space: nowrap;
}

.ai-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.ai-btn.primary {
  background: var(--accent);
  border: 1px solid var(--accent);
  color: #fff;
}

.ai-btn.primary:hover:not(:disabled) {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
}

.ai-btn.ghost {
  background: transparent;
  border: 1px solid var(--rule-strong);
  color: var(--ink-3);
}

.ai-btn.ghost:hover {
  border-color: var(--ink-4);
  color: var(--ink-2);
  background: var(--surface-sunk);
}

/* 相邻底部按钮之间保持明确间距 */
.ai-btn + .ai-btn {
  margin-left: 12px;
}

/* ===== 弹窗底部：按钮右对齐并保持间距，与内容区以发丝线分隔 ===== */
:deep(.el-dialog__footer) {
  display: flex;
  justify-content: flex-end;
  gap: var(--sp-2);
  border-top: 1px solid var(--rule);
  margin-top: var(--sp-4);
  padding-top: var(--sp-3);
}
</style>
