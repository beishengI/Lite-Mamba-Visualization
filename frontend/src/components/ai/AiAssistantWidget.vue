<!--
  全局悬浮 AI 助手（右下角常驻）
  - 卡通立体形象「湖小医」：白大褂 + 护士帽十字 + 听诊器
  - 展开面板：接入平台实验库（E001–E016）上下文 + 流式对话 + 实时语音输入
  - Markdown 支持表格 / 列表 / 标题，实验对比结果直接渲染成表格
-->
<template>
  <Teleport to="body">
    <div class="aiw-root" :class="{ open }">
      <transition name="aiw-pop">
        <section v-if="open" class="aiw-panel" role="dialog" aria-label="湖小医 · Lite-Mamba 智能助手">
          <header class="aiw-header">
            <div class="aiw-brand">
              <span class="aiw-head-avatar">
                <MedicalMascot :size="38" :gender="gender" variant="sticker" />
              </span>
              <div class="aiw-brand-text">
                <div class="aiw-title">湖小医 · 科研助手</div>
                <div class="aiw-sub">
                  <span class="aiw-status-dot"></span>
                  {{ sliceActive ? "切片解读 · 可继续追问 · 非诊断依据" : `已接入 ${experiments.length || 16} 组实验数据 · 非诊断依据` }}
                </div>
              </div>
            </div>
            <div class="aiw-header-actions">
              <div class="aiw-gender" role="group" aria-label="切换湖小医形象">
                <button
                  type="button"
                  class="aiw-gender-btn"
                  :class="{ active: gender === 'male' }"
                  :aria-pressed="gender === 'male'"
                  title="切换为湖小医男生版"
                  @click="setGender('male')"
                >
                  男生
                </button>
                <button
                  type="button"
                  class="aiw-gender-btn"
                  :class="{ active: gender === 'female' }"
                  :aria-pressed="gender === 'female'"
                  title="切换为湖小医女生版"
                  @click="setGender('female')"
                >
                  女生
                </button>
              </div>
              <button class="aiw-close" type="button" aria-label="收起助手" @click="open = false">×</button>
            </div>
          </header>

          <!-- 切片解读上下文卡：预览 + 翻页 -->
          <div v-if="sliceActive" class="aiw-slice-bar">
            <div class="aiw-slice-thumb" :class="{ compare: slice?.kind === 'compare' }">
              <template v-if="slice?.kind === 'compare'">
                <img v-if="compareSrc.left" :src="compareSrc.left" alt="左侧模型分割" />
                <img v-if="compareSrc.right" :src="compareSrc.right" alt="右侧模型分割" />
              </template>
              <img v-else-if="slicePreview" :src="slicePreview" alt="当前切片" />
              <span v-else class="aiw-slice-thumb-ph">读片中…</span>
            </div>
            <div class="aiw-slice-meta">
              <div class="aiw-slice-eyebrow">正在解读当前切片</div>
              <div class="aiw-slice-caption">{{ sliceCaption }}</div>
              <div v-if="sliceCanPaginate" class="aiw-slice-pager">
                <button
                  type="button"
                  :disabled="sending || sliceIndex <= 0"
                  @click="moveSlice(-1)"
                >
                  ← 上一张
                </button>
                <span>{{ sliceIndex + 1 }} / {{ sliceTotal }}</span>
                <button
                  type="button"
                  :disabled="sending || sliceIndex >= sliceTotal - 1"
                  @click="moveSlice(1)"
                >
                  下一张 →
                </button>
              </div>
            </div>
            <button
              class="aiw-slice-exit"
              type="button"
              title="退出切片解读"
              aria-label="退出切片解读"
              @click="exitSlice"
            >
              ×
            </button>
          </div>
          <div v-if="sliceActive && !sending && messages.length" class="aiw-slice-asks">
            <button
              v-for="q in sliceQuickAsks"
              :key="q"
              type="button"
              class="aiw-slice-ask"
              @click="send(q)"
            >
              {{ q }}
            </button>
          </div>

          <div ref="bodyRef" class="aiw-messages">
            <div v-if="!messages.length" class="aiw-empty">
              <div class="aiw-empty-hero">
                <MedicalMascot :size="168" :gender="gender" class="aiw-hero-mascot" />
                <div class="aiw-speech">
                  你好呀，我是<strong>湖小医</strong>～<br />
                  E001–E016 的实验结果我都记着呢，直接问我吧！
                </div>
              </div>
              <div class="aiw-quick">
                <button
                  v-for="q in quickPrompts"
                  :key="q"
                  type="button"
                  class="aiw-quick-chip"
                  @click="send(q)"
                >
                  {{ q }}
                </button>
              </div>
            </div>

            <template v-else>
              <div
                v-for="(m, i) in messages"
                :key="i"
                class="aiw-msg"
                :class="m.role"
              >
                <span v-if="m.role === 'assistant'" class="aiw-msg-avatar" aria-hidden="true">
                  <MedicalMascot :size="30" :gender="gender" variant="sticker" />
                </span>
                <div v-if="m.role === 'assistant' && !m.content && sending" class="aiw-bubble aiw-typing">
                  {{ sliceActive ? "湖小医正在读片" : "湖小医正在思考" }}<span class="aiw-typing-dots">…</span>
                </div>
                <div v-else class="aiw-bubble md-render" v-html="renderMsg(m, i)"></div>
              </div>
              <p v-if="error" class="aiw-error">{{ error }}</p>
            </template>
          </div>

          <footer class="aiw-composer">
            <div class="aiw-input-row">
              <input
                v-model="input"
                class="aiw-input"
                type="text"
                :disabled="sending || recording"
                placeholder="问我实验指标，如 E016 比 E001 强在哪？"
                @keyup.enter="send()"
              />
              <button
                v-if="canReadAloud"
                class="aiw-mic"
                type="button"
                :disabled="ttsLoading"
                :title="ttsPlaying ? '停止朗读' : '朗读最新回复'"
                aria-label="朗读最新回复"
                @click="toggleTts"
              >
                <el-icon :size="15">
                  <component :is="ttsLoading ? 'Loading' : (ttsPlaying ? 'VideoPause' : 'VideoPlay')" />
                </el-icon>
              </button>
              <button
                class="aiw-mic"
                type="button"
                :class="{ recording, busy: transcribing }"
                :disabled="sending || transcribing"
                :title="recording ? '结束语音' : transcribing ? '识别中' : '语音输入'"
                aria-label="语音输入"
                @click="toggleVoice"
              >
                <el-icon :size="15">
                  <component :is="transcribing ? 'Loading' : (recording ? 'VideoPause' : 'Microphone')" />
                </el-icon>
              </button>
              <button
                class="aiw-send"
                type="button"
                :disabled="sending || recording || !input.trim()"
                title="发送"
                aria-label="发送"
                @click="send()"
              >
                <el-icon :size="15">
                  <component :is="sending ? 'Loading' : 'Promotion'" />
                </el-icon>
              </button>
            </div>
            <div class="aiw-foot">
              <span v-if="recording" class="aiw-rec-hint">正在实时转写 {{ recordSeconds }}s · 再点麦克风结束</span>
              <span v-else-if="voiceError" class="aiw-foot-err">{{ voiceError }}</span>
              <span v-else>AI 生成内容仅供参考，不构成诊断或治疗依据</span>
            </div>
          </footer>
        </section>
      </transition>

      <button
        class="aiw-launcher"
        type="button"
        :class="{ open }"
        :aria-expanded="open"
        aria-label="打开湖小医智能助手"
        @click="toggleOpen"
      >
        <span v-if="!open" class="aiw-launcher-tip">问实验数据 →</span>
        <span class="aiw-launcher-mascot">
          <MedicalMascot :size="108" :gender="gender" />
        </span>
      </button>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, nextTick, onBeforeUnmount } from "vue";
import { storeToRefs } from "pinia";
import { chatStream, interpretSliceStream, synthesizeSpeech } from "../../api/ai";
import type { AiChatMessage } from "../../api/ai";
import { fetchExperiments } from "../../api/experiments";
import type { ExperimentWithMetric } from "../../types";
import { useAssistantStore, type SliceInterpretRequest } from "../../stores/assistant";
import MedicalMascot from "./MedicalMascot.vue";
import { startStreamingVoice, type StreamingVoiceSession } from "../../utils/voiceRecorder";

// ===== 吉祥物性别（男生版 / 女生版，localStorage 记忆）=====
const GENDER_KEY = "hbmu_mascot_gender";
const gender = ref<"male" | "female">("male");
try {
  const saved = window.localStorage.getItem(GENDER_KEY);
  if (saved === "male" || saved === "female") gender.value = saved;
} catch {
  /* 隐私模式等场景忽略 */
}
function setGender(g: "male" | "female") {
  gender.value = g;
  try {
    window.localStorage.setItem(GENDER_KEY, g);
  } catch {
    /* noop */
  }
}

const assistant = useAssistantStore();
const { open, sliceRequest: slice } = storeToRefs(assistant);

const input = ref("");
const sending = ref(false);
const error = ref("");
const voiceError = ref("");
const messages = ref<{ role: "user" | "assistant"; content: string }[]>([]);
const bodyRef = ref<HTMLElement | null>(null);

// ===== 实验库上下文（E001–E016）=====
const experiments = ref<ExperimentWithMetric[]>([]);
const experimentsLoading = ref(false);
const experimentsFailed = ref(false);

async function loadExperiments() {
  if (experimentsLoading.value || experiments.value.length) return;
  experimentsLoading.value = true;
  experimentsFailed.value = false;
  try {
    const res = await fetchExperiments();
    if (Array.isArray(res)) experiments.value = res;
  } catch (e) {
    experimentsFailed.value = true;
  } finally {
    experimentsLoading.value = false;
  }
}

function buildExperimentContext(): string {
  if (!experiments.value.length) {
    return experimentsFailed.value
      ? "（实验库暂不可用：/api/experiments 请求失败，请如实告知用户暂时无法读取实验数据，不要编造数字。）"
      : "（实验库尚未加载完成，请提示用户稍后重试。）";
  }
  const num = (v: number | null | undefined, d = 4) =>
    typeof v === "number" && !Number.isNaN(v) ? v.toFixed(d) : "-";
  const flags = (e: ExperimentWithMetric) => {
    const on: string[] = [];
    if (e.has_mas) on.push("MAS");
    if (e.has_hlmcb) on.push("HLMCB");
    if (e.has_se) on.push("SE");
    if (e.has_agd) on.push("AGD");
    return on.length ? on.join("+") : "无";
  };
  return experiments.value
    .map((e) => {
      const m = e.metric;
      const cfg = [
        e.width_scale != null ? `width=${e.width_scale}` : "",
        e.norm_type ? `norm=${e.norm_type}` : "",
        e.mamba_policy ? `mamba=${e.mamba_policy}` : "",
        `模块=${flags(e)}`,
      ]
        .filter(Boolean)
        .join(",");
      return (
        `${e.exp_id} | ${e.model_name} | 分组:${e.exp_group} | ${cfg} | ` +
        `Dice TC/WT/ET/Avg=${num(m.dice_tc)}/${num(m.dice_wt)}/${num(m.dice_et)}/${num(m.dice_avg)} | ` +
        `HD95 TC/WT/ET/Avg=${num(m.hd95_tc, 2)}/${num(m.hd95_wt, 2)}/${num(m.hd95_et, 2)}/${num(m.hd95_avg, 2)} mm | ` +
        `Params=${num(m.params_m, 3)} M | FLOPs=${num(m.flops_g, 3)} G | ` +
        `Time=${num(m.inference_time_s, 4)} s | FPS=${num(m.fps, 1)} | Mem=${num(m.gpu_memory_gb, 2)} GB`
      );
    })
    .join("\n");
}

function buildSystemPrompt(): string {
  return (
    "你是「湖小医」，湖北医药学院 Lite-Mamba 脑肿瘤分割平台的卡通科研助手，形象是穿白大褂、戴护士帽、挂听诊器的小医生。" +
    "平台数据为 BraTS 2023 胶质瘤多模态 MRI 数据集（共 1251 例：训练 875 / 验证 125 / 测试 251），包含 E001–E016 共 16 组实验。" +
    "各指标含义：Dice（TC 肿瘤核心 / WT 全肿瘤 / ET 增强肿瘤 / Avg 平均）越高越好；HD95（单位 mm）越低越好；Params(M)、FLOPs(G) 越低越轻量；Time(s)/FPS 为单例推理效率；Mem(GB) 为显存占用。" +
    "\n\n【平台实验库完整记录】（每行一个实验，字段以 | 分隔）：\n" +
    buildExperimentContext() +
    "\n\n【回答规则】" +
    "1. 用户询问任何实验编号（如 E001、E016）、指标数值、排名或对比时，必须严格以上方实验库为准，逐项核对后再回答；绝不能声称“无法读取实验库/没有实时数据”。" +
    "2. 涉及 2 组及以上实验的对比或列举，请使用标准 Markdown 表格（含表头行与 | --- | 分隔行）展示，数字保留与实验库一致的小数位。" +
    "3. 若询问的字段在实验库中不存在（例如验证集划分外信息），明确说明“实验库中未记录该字段”，不要猜测数字。" +
    "4. 可做简单差值/百分比计算，并简要解释含义（例如“参数量下降约 83.9%”），但计算必须基于表中数字。" +
    "5. 你是科研辅助工具，不对患者给出诊断或治疗结论；回答中文、简洁、专业，一般不超过 320 字。"
  );
}

const quickPrompts = [
  "E001 的完整指标是多少？",
  "E016 相比 E001 有哪些提升？",
  "E005–E010 消融实验说明了什么？",
  "哪个实验参数量最小、精度最高？",
];

// ===== 面板开关 =====
function toggleOpen() {
  open.value = !open.value;
}

watch(open, (v) => {
  if (v) {
    error.value = "";
    loadExperiments();
    scrollToBottom();
  } else {
    cancelVoice();
    stopTts();
  }
});

// 页面发起新的切片解读时（含关闭状态下再次触发），重置并开启新会话
watch(
  () => assistant.sessionSeq,
  () => {
    if (assistant.open) startSliceSession();
  }
);

onMounted(() => {
  loadExperiments();
});

// ===== Markdown 渲染（支持标题/列表/表格/粗体/行内代码）=====
function escapeHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
function renderInline(raw: string): string {
  return escapeHtml(raw)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
}
function renderMarkdown(raw: string): string {
  if (!raw) return "";
  const lines = raw.split("\n");
  const out: string[] = [];
  let listType: "ul" | "ol" | null = null;
  const closeList = () => {
    if (listType) {
      out.push(listType === "ul" ? "</ul>" : "</ol>");
      listType = null;
    }
  };
  const isTableSep = (s: string) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(s);
  const parseRow = (s: string) =>
    s.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => renderInline(c.trim()));

  let i = 0;
  while (i < lines.length) {
    const t = lines[i].trim();
    if (!t) { closeList(); i++; continue; }

    // 表格
    if (t.startsWith("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      closeList();
      const headers = parseRow(t);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(parseRow(lines[i]));
        i++;
      }
      out.push(
        '<div class="aiw-table-wrap"><table class="aiw-table"><thead><tr>' +
          headers.map((h) => `<th>${h}</th>`).join("") +
          "</tr></thead><tbody>" +
          rows.map((r) => "<tr>" + r.map((c) => `<td>${c}</td>`).join("") + "</tr>").join("") +
          "</tbody></table></div>"
      );
      continue;
    }

    // 标题
    if (/^#{1,6}\s+/.test(t)) {
      closeList();
      out.push(`<h5 class="aiw-md-h">${renderInline(t.replace(/^#{1,6}\s+/, ""))}</h5>`);
      i++;
      continue;
    }
    // 分隔线
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(t)) {
      closeList();
      out.push('<hr class="aiw-md-hr" />');
      i++;
      continue;
    }
    // 无序列表
    if (/^[-*]\s+/.test(t)) {
      if (listType !== "ul") { closeList(); out.push('<ul class="aiw-list">'); listType = "ul"; }
      out.push(`<li>${renderInline(t.replace(/^[-*]\s+/, ""))}</li>`);
      i++;
      continue;
    }
    // 有序列表
    if (/^\d+[.)]\s+/.test(t)) {
      if (listType !== "ol") { closeList(); out.push('<ol class="aiw-list">'); listType = "ol"; }
      out.push(`<li>${renderInline(t.replace(/^\d+[.)]\s+/, ""))}</li>`);
      i++;
      continue;
    }
    // 段落
    closeList();
    out.push(`<p>${renderInline(t)}</p>`);
    i++;
  }
  closeList();
  return out.join("\n");
}

function withCursor(html: string): string {
  const cursor = '<span class="aiw-cursor">▌</span>';
  if (!html) return cursor;
  const idxP = html.lastIndexOf("</p>");
  const idxLi = html.lastIndexOf("</li>");
  const idx = Math.max(idxP, idxLi);
  if (idx === -1) return html + cursor;
  return html.slice(0, idx) + cursor + html.slice(idx);
}

function renderMsg(m: { role: string; content: string }, i: number): string {
  const html = renderMarkdown(m.content);
  const streaming =
    m.role === "assistant" && sending.value && i === messages.value.length - 1;
  return streaming ? withCursor(html) : html;
}

function isNearBottom(): boolean {
  const el = bodyRef.value;
  if (!el) return true;
  return el.scrollHeight - el.scrollTop - el.clientHeight < 80;
}
function scrollToBottom() {
  nextTick(() => {
    const el = bodyRef.value;
    if (el) el.scrollTop = el.scrollHeight;
  });
}

// ===== 切片解读会话（与通用助手共用同一个面板）=====
const slicePreview = ref("");
const compareSrc = ref({ left: "", right: "" });
const sliceIndex = ref(0);
const sliceTotal = ref(0);
const sliceCaption = ref("");
const sliceActive = computed(() => !!slice.value);
const sliceCanPaginate = computed(() => sliceTotal.value > 1);
const sliceQuickAsks = ["增强区边界是否完整？", "水肿范围是否偏大？", "还需要结合哪些序列判断？"];

const PLANE_LABELS: Record<string, string> = {
  axial: "横断面",
  sagittal: "矢状面",
  coronal: "冠状面",
};

function sliceSystemPrompt(req: SliceInterpretRequest): string {
  if (req.kind === "compare") {
    return (
      "你是一名神经影像分析助手，正在对比两个脑肿瘤分割模型在同一 MRI 切片上的预测结果。" +
      "第一张图为左侧模型 (L) 的分割叠加，第二张图为右侧模型 (R) 的分割叠加，颜色含义均为：" +
      "红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，蓝色 = 增强肿瘤 (Enhancing Tumor)。" +
      "请用中文对比分析：1) 两者在肿瘤范围上的一致性与主要差异（各区域分别说明）；" +
      "2) 结合影像判断哪个模型的分割更合理，并简述理由。回答控制在 400 字以内。"
    );
  }
  return (
    "你是一名神经影像分析助手，正在协助查看脑肿瘤分割实验结果。" +
    "图片为脑部 MRI 切片，上面叠加了模型预测的分割结果，颜色含义如下：" +
    "红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，蓝色 = 增强肿瘤 (Enhancing Tumor)。" +
    "请用中文给出专业但易懂的解读：描述影像所见、各分割区域的分布特征，并对分割结果的合理性给出简要评估。回答控制在 300 字以内。"
  );
}

function sliceInitialQuestion(req: SliceInterpretRequest): string {
  return req.kind === "compare"
    ? "请对比分析这两张切片上两个模型的分割结果。"
    : "请解读这张脑肿瘤 MRI 切片及其分割叠加结果。";
}

function buildSliceUserMessage(req: SliceInterpretRequest): AiChatMessage {
  if (req.kind === "compare") {
    return {
      role: "user",
      content: [
        { type: "image", image_url: compareSrc.value.left },
        { type: "image", image_url: compareSrc.value.right },
        { type: "text", text: sliceInitialQuestion(req) },
      ],
    };
  }
  return {
    role: "user",
    content: [
      { type: "image", image_url: slicePreview.value },
      { type: "text", text: sliceInitialQuestion(req) },
    ],
  };
}

function sliceDefaultCaption(req: SliceInterpretRequest): string {
  const plane = PLANE_LABELS[req.plane || "axial"] || req.plane || "axial";
  return `${plane} · ${req.modality || "t1c"}`;
}

function resetSliceMessages() {
  messages.value = [];
  error.value = "";
}

async function startSliceSession() {
  cancelVoice();
  stopTts();
  resetSliceMessages();
  const req = slice.value;
  if (!req) return;
  sliceIndex.value = req.index ?? 0;
  sliceTotal.value = req.sliceTotal ?? 0;
  compareSrc.value = { left: "", right: "" };
  slicePreview.value = "";
  if (req.kind === "prediction") {
    sliceCaption.value = req.contextLabel || `${sliceDefaultCaption(req)} · 切片 #${sliceIndex.value + 1}`;
    await runPredictionInterpret(req, sliceIndex.value);
  } else if (req.kind === "compare") {
    compareSrc.value = {
      left: req.compareDataUrls?.left || "",
      right: req.compareDataUrls?.right || "",
    };
    sliceCaption.value = req.compareLabels
      ? `L: ${req.compareLabels.left} ｜ R: ${req.compareLabels.right}`
      : "双模型分割结果对比";
    await runImageInterpret(req);
  } else {
    slicePreview.value = req.imageDataUrl || "";
    sliceCaption.value = req.contextLabel || "当前切片";
    await runImageInterpret(req);
  }
}

async function runPredictionInterpret(req: SliceInterpretRequest, index: number) {
  if (!req.predictionId) return;
  messages.value.push({ role: "assistant", content: "" });
  sending.value = true;
  error.value = "";
  scrollToBottom();
  await new Promise<void>((resolve) => {
    interpretSliceStream(
      {
        prediction_id: req.predictionId as string,
        plane: req.plane || "axial",
        index,
        modality: req.modality || "t1c",
      },
      {
        onMeta: (meta) => {
          const b64 = meta.image_base64 as string | undefined;
          if (b64) slicePreview.value = b64.startsWith("data:") ? b64 : `data:image/png;base64,${b64}`;
          if (typeof meta.total_slices === "number") sliceTotal.value = meta.total_slices;
          if (typeof meta.index === "number") {
            sliceIndex.value = meta.index;
            if (!req.contextLabel) {
              sliceCaption.value = `${sliceDefaultCaption(req)} · 切片 #${meta.index + 1}`;
            }
          }
        },
        onDelta: (text: string) => {
          const last = messages.value[messages.value.length - 1];
          if (last && last.role === "assistant") {
            const stick = isNearBottom();
            last.content += text;
            if (stick) scrollToBottom();
          }
        },
        onDone: () => {
          sending.value = false;
          resolve();
        },
        onError: (detail: string) => {
          error.value = detail;
          sending.value = false;
          const last = messages.value[messages.value.length - 1];
          if (last && last.role === "assistant" && !last.content) messages.value.pop();
          resolve();
        },
      }
    );
  });
}

async function runImageInterpret(req: SliceInterpretRequest) {
  messages.value.push({ role: "assistant", content: "" });
  sending.value = true;
  error.value = "";
  scrollToBottom();
  await new Promise<void>((resolve) => {
    chatStream(
      [
        { role: "system", content: sliceSystemPrompt(req) },
        buildSliceUserMessage(req),
      ],
      {
        onDelta: (text: string) => {
          const last = messages.value[messages.value.length - 1];
          if (last && last.role === "assistant") {
            const stick = isNearBottom();
            last.content += text;
            if (stick) scrollToBottom();
          }
        },
        onDone: () => {
          sending.value = false;
          resolve();
        },
        onError: (detail: string) => {
          error.value = detail;
          sending.value = false;
          const last = messages.value[messages.value.length - 1];
          if (last && last.role === "assistant" && !last.content) messages.value.pop();
          resolve();
        },
      },
      0.3,
      1024
    );
  });
}

async function moveSlice(delta: number) {
  const req = slice.value;
  if (!req || sending.value) return;
  const next = sliceIndex.value + delta;
  if (next < 0 || next >= sliceTotal.value) return;

  if (req.kind === "prediction") {
    resetSliceMessages();
    sliceIndex.value = next;
    slicePreview.value = "";
    if (!req.contextLabel) sliceCaption.value = `${sliceDefaultCaption(req)} · 切片 #${next + 1}`;
    await runPredictionInterpret(req, next);
    return;
  }
  if (req.kind === "compare") {
    if (!req.fetchCompareImage) return;
    try {
      const res = await req.fetchCompareImage(next);
      resetSliceMessages();
      compareSrc.value = { left: res.left, right: res.right };
      sliceTotal.value = res.total || sliceTotal.value;
      sliceIndex.value = next;
      if (res.labels) sliceCaption.value = `L: ${res.labels.left} ｜ R: ${res.labels.right}`;
      await runImageInterpret(req);
    } catch (e: any) {
      error.value = e?.message || "切片加载失败";
    }
    return;
  }
  if (!req.fetchSliceImage) return;
  try {
    const res = await req.fetchSliceImage(next);
    resetSliceMessages();
    slicePreview.value = res.src;
    sliceTotal.value = res.total || sliceTotal.value;
    sliceIndex.value = next;
    await runImageInterpret(req);
  } catch (e: any) {
    error.value = e?.message || "切片加载失败";
  }
}

function exitSlice() {
  if (sending.value) return;
  stopTts();
  assistant.clearSlice();
  resetSliceMessages();
  slicePreview.value = "";
  compareSrc.value = { left: "", right: "" };
  sliceTotal.value = 0;
}

// ===== 发送（流式；切片模式下携带图像上下文）=====
async function send(preset?: string) {
  const q = (preset ?? input.value).trim();
  if (!q || sending.value) return;
  error.value = "";
  input.value = "";
  const req = slice.value;
  const system = req ? sliceSystemPrompt(req) : buildSystemPrompt();
  const history: AiChatMessage[] = [];
  if (req) {
    history.push(buildSliceUserMessage(req));
    for (const m of messages.value) history.push({ role: m.role, content: m.content });
  } else {
    try {
      await loadExperiments();
    } catch {
      /* 实验库失败时仍允许对话，由系统提示如实说明 */
    }
    for (const m of messages.value) history.push({ role: m.role, content: m.content });
  }

  messages.value.push({ role: "user", content: q });
  messages.value.push({ role: "assistant", content: "" });
  scrollToBottom();
  sending.value = true;

  chatStream(
    [{ role: "system", content: system }, ...history, { role: "user", content: q }],
    {
      onDelta: (text: string) => {
        const stick = isNearBottom();
        const last = messages.value[messages.value.length - 1];
        if (last && last.role === "assistant") last.content += text;
        if (stick) scrollToBottom();
      },
      onDone: () => {
        sending.value = false;
      },
      onError: (detail: string) => {
        messages.value.splice(messages.value.length - 2, 2);
        input.value = q;
        error.value = detail;
        sending.value = false;
      },
    },
    req ? 0.3 : 0.4,
    1024
  );
}

// ===== 朗读最新回复（TTS）=====
const ttsLoading = ref(false);
const ttsPlaying = ref(false);
let ttsAudio: HTMLAudioElement | null = null;
let ttsUrl: string | null = null;

const canReadAloud = computed(() => {
  const last = messages.value[messages.value.length - 1];
  return !!last && last.role === "assistant" && !!last.content.trim() && !sending.value;
});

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
  const last = messages.value[messages.value.length - 1];
  const text = (last?.content || "").replace(/[*#`>|]/g, "").trim().slice(0, 600);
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

// ===== 语音输入（实时转写）=====
const recording = ref(false);
const transcribing = ref(false);
const recordSeconds = ref(0);
let voiceSession: StreamingVoiceSession | null = null;
let recordTimer: number | null = null;
let voiceBaseText = "";

function clearTimer() {
  if (recordTimer !== null) {
    window.clearInterval(recordTimer);
    recordTimer = null;
  }
}
function applyVoiceText(text: string) {
  const clean = (text || "").trim();
  if (!clean) return;
  input.value = voiceBaseText ? `${voiceBaseText} ${clean}` : clean;
}
function cancelVoice() {
  clearTimer();
  if (voiceSession) {
    try { voiceSession.cancel(); } catch { /* noop */ }
    voiceSession = null;
  }
  recording.value = false;
  transcribing.value = false;
}
async function toggleVoice() {
  if (transcribing.value) return;
  if (recording.value) {
    await stopVoice();
    return;
  }
  voiceError.value = "";
  voiceBaseText = input.value.trim();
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
      if (recordSeconds.value >= 60) stopVoice();
    }, 1000);
  } catch (e: any) {
    voiceSession = null;
    recording.value = false;
    voiceError.value = "无法启动语音输入：" + (e?.message || "请检查浏览器麦克风权限");
  }
}
async function stopVoice() {
  if (!voiceSession) return;
  const session = voiceSession;
  voiceSession = null;
  clearTimer();
  recording.value = false;
  transcribing.value = true;
  try {
    const finalText = (await session.stop()).trim();
    if (finalText) applyVoiceText(finalText);
  } catch (e: any) {
    voiceError.value = "语音识别失败：" + (e?.message || "请稍后重试");
  } finally {
    transcribing.value = false;
  }
}

onBeforeUnmount(() => {
  cancelVoice();
  stopTts();
});
</script>

<style scoped>
.aiw-root {
  position: fixed;
  right: 20px;
  bottom: 18px;
  z-index: 1200;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
}

/* ===== 悬浮入口：湖小医 + 气泡 ===== */
.aiw-launcher {
  position: relative;
  display: flex;
  align-items: flex-end;
  gap: 2px;
  padding: 0;
  border: none;
  background: transparent;
  cursor: pointer;
  filter: drop-shadow(0 14px 18px rgba(0, 68, 62, 0.22));
  transition: transform 0.2s ease, filter 0.2s ease;
}

.aiw-launcher:hover {
  transform: translateY(-3px);
  filter: drop-shadow(0 18px 22px rgba(0, 68, 62, 0.3));
}

.aiw-launcher-mascot {
  display: block;
  animation: aiw-bob 3.6s ease-in-out infinite;
}

.aiw-launcher:hover .aiw-launcher-mascot {
  animation-play-state: paused;
}

.aiw-launcher-tip {
  position: relative;
  margin-bottom: 48px;
  margin-right: -10px;
  padding: 6px 12px;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--accent-ink);
  background: var(--surface);
  border: 1px solid var(--accent);
  border-radius: 12px 12px 2px 12px;
  box-shadow: 0 6px 16px -8px rgba(0, 68, 62, 0.35);
  white-space: nowrap;
  z-index: 2;
}

.aiw-launcher-tip::after {
  content: "";
  position: absolute;
  right: -1px;
  bottom: -6px;
  width: 10px;
  height: 10px;
  background: var(--surface);
  border-right: 1px solid var(--accent);
  border-bottom: 1px solid var(--accent);
  transform: rotate(35deg);
  border-radius: 0 0 2px 0;
}

@keyframes aiw-bob {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}

/* ===== 面板 ===== */
.aiw-panel {
  width: 404px;
  max-width: calc(100vw - 28px);
  height: min(640px, calc(100vh - 148px));
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--rule-strong);
  border-radius: 16px;
  box-shadow: 0 28px 70px -30px rgba(0, 58, 53, 0.45), 0 4px 14px rgba(26, 26, 26, 0.08);
  overflow: hidden;
}

.aiw-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px 10px 14px;
  background: linear-gradient(135deg, #eef8f6 0%, #fbf7f0 100%);
  border-bottom: 1px solid var(--rule);
  flex: none;
}

.aiw-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.aiw-head-avatar {
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  flex: none;
  overflow: hidden;
}

.aiw-header-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: none;
}

.aiw-gender {
  display: inline-flex;
  padding: 2px;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid #cfe6e1;
  border-radius: 999px;
}

.aiw-gender-btn {
  padding: 2px 8px;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: var(--ink-3);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  line-height: 1.5;
  cursor: pointer;
  transition: all var(--t-fast);
}

.aiw-gender-btn:hover {
  color: var(--accent-ink);
}

.aiw-gender-btn.active {
  background: var(--accent);
  color: #fff;
}

.aiw-brand-text {
  min-width: 0;
}

.aiw-title {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-1);
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.aiw-sub {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 1px;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-weight: 500;
}

.aiw-status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #27b98f;
  box-shadow: 0 0 0 3px rgba(39, 185, 143, 0.15);
  flex: none;
}

.aiw-close {
  width: 28px;
  height: 28px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--ink-4);
  font-size: 20px;
  line-height: 1;
  cursor: pointer;
  flex: none;
}

.aiw-close:hover {
  color: var(--accent-ink);
  background: rgba(0, 133, 122, 0.08);
}

/* ===== 切片解读上下文条 ===== */
.aiw-slice-bar {
  flex: none;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: var(--paper);
  border-bottom: 1px solid var(--rule);
}

.aiw-slice-thumb {
  width: 92px;
  height: 92px;
  flex: none;
  border-radius: 8px;
  overflow: hidden;
  background: #0e1116;
  display: flex;
  align-items: center;
  justify-content: center;
}

.aiw-slice-thumb.compare {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 2px;
}

.aiw-slice-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.aiw-slice-thumb-ph {
  font-size: var(--fs-micro);
  color: #9fb3ae;
}

.aiw-slice-meta {
  flex: 1;
  min-width: 0;
}

.aiw-slice-eyebrow {
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--accent-ink);
  letter-spacing: var(--ls-meta);
}

.aiw-slice-caption {
  margin-top: 2px;
  font-size: var(--fs-micro);
  line-height: 1.45;
  color: var(--ink-3);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.aiw-slice-pager {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

.aiw-slice-pager button {
  padding: 2px 8px;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  border: 1px solid var(--rule-strong);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink-3);
  cursor: pointer;
  transition: all var(--t-fast);
}

.aiw-slice-pager button:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent-ink);
}

.aiw-slice-pager button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.aiw-slice-exit {
  align-self: flex-start;
  width: 22px;
  height: 22px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--ink-4);
  font-size: 16px;
  line-height: 1;
  cursor: pointer;
  flex: none;
}

.aiw-slice-exit:hover {
  background: rgba(0, 0, 0, 0.05);
  color: var(--ink-1);
}

.aiw-slice-asks {
  flex: none;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 8px 12px;
  background: var(--paper);
  border-bottom: 1px solid var(--rule);
}

.aiw-slice-ask {
  padding: 3px 9px;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--accent-ink);
  background: var(--surface);
  border: 1px solid #cfe6e1;
  border-radius: 999px;
  cursor: pointer;
  transition: all var(--t-fast);
}

.aiw-slice-ask:hover {
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}

.aiw-typing {
  color: var(--ink-3);
  font-size: var(--fs-meta);
}

/* ===== 消息区 ===== */
.aiw-messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 14px 12px;
  background: linear-gradient(180deg, #fbf9f5 0%, #f7f4ee 100%);
  display: flex;
  flex-direction: column;
  gap: 12px;
  font-weight: 400;
}

.aiw-messages::-webkit-scrollbar {
  width: 5px;
}

.aiw-messages::-webkit-scrollbar-thumb {
  background: var(--ink-5);
  border-radius: 4px;
}

/* 空状态：湖小医 + 对话气泡 */
.aiw-empty {
  margin: auto 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 4px 6px;
}

.aiw-empty-hero {
  position: relative;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  width: 100%;
}

.aiw-hero-mascot {
  animation: aiw-bob 3.6s ease-in-out infinite;
  filter: drop-shadow(0 12px 16px rgba(0, 68, 62, 0.16));
  flex: none;
}

.aiw-speech {
  position: relative;
  margin-left: -12px;
  margin-bottom: 34px;
  padding: 9px 12px;
  font-size: var(--fs-micro);
  line-height: 1.6;
  color: var(--ink-2);
  background: var(--surface);
  border: 1px solid #cfe6e1;
  border-radius: 12px 12px 12px 2px;
  box-shadow: 0 8px 18px -12px rgba(0, 68, 62, 0.35);
}

.aiw-speech::after {
  content: "";
  position: absolute;
  left: -6px;
  bottom: 12px;
  width: 10px;
  height: 10px;
  background: var(--surface);
  border-left: 1px solid #cfe6e1;
  border-bottom: 1px solid #cfe6e1;
  transform: rotate(45deg);
}

.aiw-speech strong {
  color: var(--accent-ink);
}

.aiw-quick {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  width: 100%;
}

.aiw-quick-chip {
  padding: 6px 10px;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--accent-ink);
  background: var(--surface);
  border: 1px solid #cfe6e1;
  border-radius: 10px;
  cursor: pointer;
  transition: all var(--t-fast);
  text-align: left;
}

.aiw-quick-chip:hover {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
  transform: translateY(-1px);
}

.aiw-msg {
  display: flex;
  gap: 7px;
  align-items: flex-start;
}

.aiw-msg.user {
  justify-content: flex-end;
}

.aiw-msg-avatar {
  flex: none;
  margin-top: 1px;
  width: 28px;
  height: 28px;
}

.aiw-bubble {
  max-width: 86%;
  padding: 9px 12px;
  font-size: var(--fs-meta);
  line-height: 1.65;
  color: var(--ink-2);
  border-radius: 12px;
  word-break: break-word;
}

.aiw-msg.user .aiw-bubble {
  background: var(--accent);
  color: #fff;
  border: 1px solid var(--accent-deep);
  border-radius: 12px 12px 3px 12px;
}

.aiw-msg.assistant .aiw-bubble {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: 3px 12px 12px 12px;
  box-shadow: 0 2px 8px -6px rgba(26, 26, 26, 0.2);
  flex: 1;
  min-width: 0;
}

.aiw-bubble :deep(p) {
  margin: 0 0 5px;
}

.aiw-bubble :deep(p:last-child) {
  margin-bottom: 0;
}

.aiw-bubble :deep(.aiw-list) {
  margin: 0 0 5px;
  padding-left: 18px;
}

.aiw-bubble :deep(.aiw-list li) {
  margin: 2px 0;
}

.aiw-bubble :deep(.aiw-md-h) {
  margin: 2px 0 5px;
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-1);
}

.aiw-bubble :deep(.aiw-md-hr) {
  border: none;
  border-top: 1px solid var(--rule);
  margin: 6px 0;
}

.aiw-bubble :deep(strong) {
  color: var(--ink-1);
}

.aiw-msg.user .aiw-bubble :deep(strong) {
  color: #fff;
}

.aiw-bubble :deep(code) {
  padding: 1px 4px;
  font-family: var(--font-mono);
  font-size: 0.92em;
  background: rgba(0, 133, 122, 0.08);
  border-radius: 3px;
}

/* Markdown 表格 */
.aiw-bubble :deep(.aiw-table-wrap) {
  margin: 6px 0;
  overflow-x: auto;
  border: 1px solid var(--rule);
  border-radius: 8px;
}

.aiw-bubble :deep(.aiw-table) {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--fs-micro);
  line-height: 1.45;
  white-space: nowrap;
}

.aiw-bubble :deep(.aiw-table th),
.aiw-bubble :deep(.aiw-table td) {
  padding: 5px 8px;
  text-align: left;
  border-bottom: 1px solid var(--rule);
}

.aiw-bubble :deep(.aiw-table th) {
  background: var(--surface-sunk);
  color: var(--ink-1);
  font-weight: 600;
}

.aiw-bubble :deep(.aiw-table tbody tr:last-child td) {
  border-bottom: none;
}

.aiw-bubble :deep(.aiw-table tbody tr:nth-child(even) td) {
  background: #fbfaf7;
}

.aiw-bubble :deep(.aiw-cursor) {
  display: inline;
  color: var(--accent);
  margin-left: 1px;
  animation: aiw-blink 0.9s step-end infinite;
}

@keyframes aiw-blink {
  50% { opacity: 0; }
}

.aiw-error {
  margin: 0;
  font-size: var(--fs-micro);
  color: var(--signal-neg);
}

/* ===== 输入区 ===== */
.aiw-composer {
  flex: none;
  padding: 10px 12px 9px;
  background: var(--surface);
  border-top: 1px solid var(--rule);
}

.aiw-input-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.aiw-input {
  flex: 1;
  min-width: 0;
  height: 38px;
  padding: 0 12px;
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-1);
  background: var(--paper);
  border: 1px solid var(--rule-strong);
  border-radius: 10px;
  outline: none;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.aiw-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(0, 133, 122, 0.1);
}

.aiw-input:disabled {
  opacity: 0.7;
}

.aiw-mic,
.aiw-send {
  width: 38px;
  height: 38px;
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  cursor: pointer;
  transition: all var(--t-fast);
}

.aiw-mic {
  border: 1px solid var(--rule-strong);
  background: var(--surface);
  color: var(--ink-2);
}

.aiw-mic:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent-ink);
}

.aiw-mic.recording {
  background: var(--accent);
  border-color: var(--accent);
  color: #fff;
  animation: aiw-mic-pulse 1.2s ease-in-out infinite;
}

@keyframes aiw-mic-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(0, 133, 122, 0.3); }
  50% { box-shadow: 0 0 0 6px rgba(0, 133, 122, 0.08); }
}

.aiw-send {
  border: 1px solid var(--accent);
  background: var(--accent);
  color: #fff;
}

.aiw-send:hover:not(:disabled) {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
}

.aiw-mic:disabled,
.aiw-send:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.aiw-foot {
  margin-top: 6px;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  text-align: center;
  line-height: 1.4;
  font-weight: 400;
}

.aiw-foot-err,
.aiw-rec-hint {
  color: var(--signal-warn);
}

/* ===== 面板动效 ===== */
.aiw-pop-enter-active,
.aiw-pop-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
  transform-origin: bottom right;
}

.aiw-pop-enter-from,
.aiw-pop-leave-to {
  opacity: 0;
  transform: translateY(10px) scale(0.97);
}

@media (max-width: 640px) {
  .aiw-root {
    right: 10px;
    bottom: 10px;
  }
  .aiw-launcher-tip {
    display: none;
  }
  .aiw-panel {
    height: min(560px, calc(100vh - 130px));
  }
}
</style>
