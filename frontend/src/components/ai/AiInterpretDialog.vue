<!-- AI 切片解读对话框：调用后端 /api/ai/interpret-slice，由 Qwen3-VL 解读 MRI+分割叠加图 -->
<template>
  <el-dialog
    v-model="visible"
    title="AI 解读切片"
    width="620px"
    align-center
    destroy-on-close
    @open="fetchInterpretation"
  >
    <div class="ai-meta mono">
      <span>{{ metaLabel }}</span>
      <span v-if="result?.usage" class="ai-tokens">
        tokens: {{ result.usage.total_tokens }}
      </span>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="ai-loading">
      <el-icon class="is-loading" :size="18"><Loading /></el-icon>
      <div class="ai-loading-text">
        <p>Qwen3-VL 正在解读切片，32B 模型推理可能需要 30~120 秒…</p>
        <p class="ai-loading-sub">请确认 HPC 隧道已建立且模型服务处于运行状态</p>
      </div>
    </div>

    <!-- 失败 -->
    <el-alert
      v-else-if="error"
      type="error"
      :closable="false"
      show-icon
      class="ai-error"
    >
      <template #title>解读失败</template>
      {{ error }}
    </el-alert>

    <!-- 结果 -->
    <div v-else-if="result" class="ai-content">{{ result.content }}</div>

    <template #footer>
      <button class="ai-btn ghost" @click="visible = false">关闭</button>
      <button
        class="ai-btn primary"
        :disabled="loading"
        @click="fetchInterpretation"
      >
        <el-icon :size="14">
          <component :is="loading ? 'Loading' : 'RefreshRight'" />
        </el-icon>
        <span>{{ loading ? "解读中..." : "重新解读" }}</span>
      </button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import { Loading } from "@element-plus/icons-vue";
import { interpretSlice, chatWithAi } from "../../api/ai";
import type { InterpretSliceResponse } from "../../api/ai";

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
}>();

const emit = defineEmits<{
  (e: "update:modelValue", v: boolean): void;
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (v: boolean) => emit("update:modelValue", v),
});

const PLANE_LABELS: Record<string, string> = {
  axial: "横断面",
  sagittal: "矢状面",
  coronal: "冠状面",
};

const metaLabel = computed(() => {
  if (props.imageDataUrl) {
    return props.contextLabel || "对比视图当前切片";
  }
  const plane = PLANE_LABELS[props.plane || ""] || props.plane || "";
  return `${plane} · 切片 #${props.index ?? "?"} · ${props.modality || "t1c"}`;
});

const loading = ref(false);
const error = ref("");
const result = ref<InterpretSliceResponse | null>(null);

// 图像模式的系统提示词（与后端 interpret-slice 保持一致）
const IMAGE_SYSTEM_PROMPT =
  "你是一名神经影像分析助手，正在协助查看脑肿瘤分割实验结果。" +
  "图片为脑部 MRI 切片，上面叠加了模型预测的分割结果，颜色含义如下：" +
  "红色 = 坏死/非增强肿瘤核心 (NCR/NET)，绿色 = 瘤周水肿 (Edema)，" +
  "蓝色 = 增强肿瘤 (Enhancing Tumor)。" +
  "请用中文给出专业但易懂的解读：描述影像所见、各分割区域的分布特征，" +
  "并对分割结果的合理性给出简要评估。回答控制在 300 字以内。";

async function fetchInterpretation() {
  if (loading.value) return;
  loading.value = true;
  error.value = "";
  result.value = null;
  try {
    if (props.imageDataUrl) {
      // 模式二：前端截图 → chat 代理
      const res = await chatWithAi(
        [
          { role: "system", content: IMAGE_SYSTEM_PROMPT },
          {
            role: "user",
            content: [
              { type: "image", image_url: props.imageDataUrl },
              { type: "text", text: "请解读这张脑肿瘤 MRI 切片及其分割叠加结果。" },
            ],
          },
        ],
        0.3,
        1024
      );
      result.value = {
        prediction_id: "",
        plane: props.plane || "",
        index: props.index ?? 0,
        content: res.content,
        usage: res.usage,
      };
    } else {
      // 模式一：后端渲染快照
      if (!props.predictionId) {
        error.value = "缺少 prediction_id 或截图数据";
        return;
      }
      result.value = await interpretSlice({
        prediction_id: props.predictionId,
        plane: props.plane || "axial",
        index: props.index,
        modality: props.modality || "t1c",
      });
    }
  } catch (e: any) {
    const detail =
      e?.response?.data?.detail || e?.message || "未知错误，请稍后重试";
    error.value = typeof detail === "string" ? detail : JSON.stringify(detail);
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.ai-meta {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  letter-spacing: 0.04em;
  margin-bottom: 14px;
  display: flex;
  justify-content: space-between;
}

.ai-loading {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 24px 4px;
  color: var(--accent-ink);
}

.ai-loading-text p {
  margin: 0;
  font-size: var(--fs-body);
  line-height: var(--lh-normal);
}

.ai-loading-sub {
  color: var(--ink-4);
  font-size: var(--fs-meta) !important;
  margin-top: 4px !important;
}

.ai-error {
  margin: 8px 0;
}

.ai-content {
  font-size: var(--fs-body);
  line-height: var(--lh-normal);
  color: var(--ink-2);
  white-space: pre-wrap;
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 14px 16px;
  max-height: 46vh;
  overflow-y: auto;
}

.ai-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  font-size: var(--fs-meta);
  border-radius: 6px;
  cursor: pointer;
  transition: opacity 0.15s;
}

.ai-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.ai-btn.primary {
  background: var(--accent);
  border: 1px solid var(--accent);
  color: #fff;
}

.ai-btn.primary:hover:not(:disabled) {
  background: var(--accent-deep);
}

.ai-btn.ghost {
  background: transparent;
  border: 1px solid var(--rule-strong);
  color: var(--ink-3);
}

.ai-btn.ghost:hover {
  border-color: var(--ink-4);
}
</style>
