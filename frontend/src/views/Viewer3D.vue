<template>
  <div class="viewer3d">
    <!-- 期刊式页头 -->
    <header v-reveal class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">02</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">病例查看</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="三维切片浏览"
            :char-stagger="40"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          左侧选择测试集病例，顶部切换实验，三视图滚轮浏览切片，
          底部调节预测叠加透明度与 MRI 模态。
        </p>
      </div>
      <div class="masthead-right">
        <div class="masthead-stat">
          <span class="stat-label">病例数</span>
          <span class="stat-value mono">
            <AnimatedNumber
              v-if="uiStore.enhanced"
              :value="cases.length"
              :decimals="0"
              :duration="900"
              :group="false"
              :aria-label="`病例数 ${cases.length}`"
            />
            <template v-else>{{ cases.length }}</template>
          </span>
        </div>
      </div>
    </header>

    <!-- 主体两栏 -->
    <div class="viewer-layout">
      <!-- 左侧：病例列表 -->
      <aside class="sidebar">
        <header class="sidebar-head">
          <span class="sidebar-eyebrow">测试集病例</span>
          <span class="sidebar-count mono">{{ cases.length }}</span>
        </header>
        <ThumbnailGrid
          :cases="cases"
          :loading="casesLoading"
          :modelValue="selectedCase"
          @update:modelValue="onSelectCase"
        />
      </aside>

      <!-- 右侧：查看器 -->
      <main v-reveal class="main-area">
        <!-- 顶部选择器行 -->
        <div class="toolbar">
          <div class="toolbar-group">
            <span class="toolbar-label">模式</span>
            <el-radio-group v-model="viewMode" size="small">
              <el-radio-button value="single">单实验</el-radio-button>
              <el-radio-button value="compare">双实验对比</el-radio-button>
            </el-radio-group>
          </div>
          <span class="toolbar-sep"></span>
          <div class="toolbar-group">
            <span class="toolbar-label">左实验</span>
            <el-select
              v-model="selectedExpId"
              placeholder="选择左实验"
              size="small"
              style="width: 200px"
              :loading="expLoading"
              @change="onExpChange"
            >
              <el-option
                v-for="exp in experiments"
                :key="exp.exp_id"
                :label="exp.model_name"
                :value="exp.exp_id"
              >
                <span>{{ exp.model_name }}</span>
                <span class="exp-id-tag mono">({{ exp.exp_id }})</span>
              </el-option>
            </el-select>
          </div>
          <template v-if="viewMode === 'compare'">
            <span class="toolbar-sep"></span>
            <div class="toolbar-group">
              <span class="toolbar-label">右实验</span>
              <el-select
                v-model="selectedRightExpId"
                placeholder="选择右实验"
                size="small"
                style="width: 200px"
                :loading="expLoading"
                @change="onRightExpChange"
              >
                <el-option
                  v-for="exp in experiments"
                  :key="exp.exp_id"
                  :label="exp.model_name"
                  :value="exp.exp_id"
                  :disabled="exp.exp_id === selectedExpId"
                >
                  <span>{{ exp.model_name }}</span>
                  <span class="exp-id-tag mono">({{ exp.exp_id }})</span>
                </el-option>
              </el-select>
            </div>
          </template>
          <span class="toolbar-sep"></span>
          <div class="toolbar-group">
            <span class="toolbar-label">显示</span>
            <el-radio-group v-model="displayMode" size="small">
              <el-radio-button v-if="viewMode === 'single'" value="all"
                >三视图</el-radio-button
              >
              <el-radio-button value="axial">横断</el-radio-button>
              <el-radio-button value="sagittal">矢状</el-radio-button>
              <el-radio-button value="coronal">冠状</el-radio-button>
            </el-radio-group>
          </div>
          <span v-if="viewMode === 'single'" class="toolbar-sep"></span>
          <div v-if="viewMode === 'single'" class="toolbar-group">
            <el-checkbox v-model="show3d">肿瘤 3D</el-checkbox>
          </div>
          <template v-if="viewMode === 'compare'">
            <span class="toolbar-sep"></span>
            <div class="toolbar-group">
              <el-checkbox v-model="showDiff">差异图</el-checkbox>
            </div>
          </template>
          <span class="toolbar-sep"></span>
          <div class="toolbar-group current-case">
            <span class="toolbar-label">病例</span>
            <span class="current-case-id mono">{{
              selectedCase?.case_id ?? "—"
            }}</span>
          </div>
        </div>

        <!-- 快捷键提示条 -->
        <div class="hint-strip">
          <span class="hint-eyebrow">操作</span>
          <span class="hint-item">
            <kbd class="kbd">滚轮</kbd>
            <span>切换切片</span>
          </span>
          <span class="hint-item">
            <kbd class="kbd">←</kbd>
            <kbd class="kbd">→</kbd>
            <span>步进 1</span>
          </span>
          <span class="hint-item">
            <kbd class="kbd">PgUp</kbd>
            <kbd class="kbd">PgDn</kbd>
            <span>步进 5</span>
          </span>
          <span class="hint-item">
            <kbd class="kbd">Home</kbd>
            <kbd class="kbd">End</kbd>
            <span>首尾跳转</span>
          </span>
          <span class="hint-item">
            <kbd class="kbd">悬停</kbd>
            <span>显示切片滑块</span>
          </span>
        </div>

        <!-- 切片查看器网格 -->
        <!-- 单实验模式：原 3 视图布局（可选右侧 3D 肿瘤面板） -->
        <div
          v-if="viewMode === 'single'"
          class="single-workspace"
          :class="{ 'with-3d': show3d }"
        >
          <div class="viewer-grid" :class="{ single: displayMode !== 'all' }">
            <SliceViewer
              v-if="displayMode === 'all' || displayMode === 'axial'"
              :caseId="selectedCase?.case_id ?? ''"
              :expId="selectedExpId"
              plane="axial"
              :sliceIndex="sliceAxial"
              :opacity="overlayOpacity"
              :showPrediction="showPrediction"
              :modality="selectedModality"
              @update:sliceIndex="sliceAxial = $event"
              :class="{ focused: displayMode === 'axial' }"
            />
            <SliceViewer
              v-if="displayMode === 'all' || displayMode === 'sagittal'"
              :caseId="selectedCase?.case_id ?? ''"
              :expId="selectedExpId"
              plane="sagittal"
              :sliceIndex="sliceSagittal"
              :opacity="overlayOpacity"
              :showPrediction="showPrediction"
              :modality="selectedModality"
              @update:sliceIndex="sliceSagittal = $event"
              :class="{ focused: displayMode === 'sagittal' }"
            />
            <SliceViewer
              v-if="displayMode === 'all' || displayMode === 'coronal'"
              :caseId="selectedCase?.case_id ?? ''"
              :expId="selectedExpId"
              plane="coronal"
              :sliceIndex="sliceCoronal"
              :opacity="overlayOpacity"
              :showPrediction="showPrediction"
              :modality="selectedModality"
              @update:sliceIndex="sliceCoronal = $event"
              :class="{ focused: displayMode === 'coronal' }"
            />
          </div>

          <!-- 真 3D 肿瘤表面网格面板 -->
          <aside v-if="show3d" class="panel3d">
            <div class="col-header">
              <span class="col-tag mono">3D</span>
              <span class="col-label">肿瘤表面 · 与滑块联动</span>
            </div>
            <div class="panel3d-body">
              <Tumor3DViewer
                source="case"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedExpId"
                :crosshair="meshCrosshair"
                :modality="selectedModality"
                @update:crosshair="onMeshCrosshairUpdate"
                @meta="onMeshMeta"
              />
            </div>
          </aside>
        </div>

        <!-- 双实验对比模式：左 | 右 (| 差异) -->
        <div
          v-if="viewMode === 'compare'"
          class="compare-toolbar"
        >
          <button class="ai-interpret-btn" @click="onCompareAiInterpret">
            <el-icon :size="13"><MagicStick /></el-icon>
            <span>AI 解读当前切片</span>
          </button>
          <span class="compare-toolbar-hint">截取左侧视图当前画面，由 Qwen3-VL 解读</span>
          <el-checkbox v-model="show3d" class="compare-3d-toggle">肿瘤 3D 对比</el-checkbox>
        </div>
        <div
          v-if="viewMode === 'compare'"
          class="viewer-grid compare-grid"
          :class="{ 'with-diff': showDiff }"
        >
          <div class="compare-col">
            <div class="col-header">
              <span class="col-tag mono">L</span>
              <span class="col-label">{{ leftExpLabel }}</span>
            </div>
            <SliceViewer
              ref="compareLeftViewer"
              :caseId="selectedCase?.case_id ?? ''"
              :expId="selectedExpId"
              :plane="comparePlane"
              :sliceIndex="currentSliceIndex"
              :opacity="overlayOpacity"
              :showPrediction="showPrediction"
              :modality="selectedModality"
              @update:sliceIndex="onCompareSliceChange"
            />
          </div>
          <div class="compare-col">
            <div class="col-header">
              <span class="col-tag mono">R</span>
              <span class="col-label">{{ rightExpLabel }}</span>
            </div>
            <SliceViewer
              :caseId="selectedCase?.case_id ?? ''"
              :expId="selectedRightExpId"
              :plane="comparePlane"
              :sliceIndex="currentSliceIndex"
              :opacity="overlayOpacity"
              :showPrediction="showPrediction"
              :modality="selectedModality"
              @update:sliceIndex="onCompareSliceChange"
            />
          </div>
          <div v-if="showDiff" class="compare-col">
            <div class="col-header">
              <span class="col-tag mono">Δ</span>
              <span class="col-label">差异图</span>
            </div>
            <DiffSliceViewer
              :caseId="selectedCase?.case_id ?? ''"
              :leftExpId="selectedExpId"
              :rightExpId="selectedRightExpId"
              :plane="comparePlane"
              :sliceIndex="currentSliceIndex"
              :modality="selectedModality"
              @update:sliceIndex="onCompareSliceChange"
            />
          </div>
        </div>

        <!-- 双实验 3D 对比：两块面板共享同一 crosshair，切换切片实时同步 -->
        <div v-if="viewMode === 'compare' && show3d" class="compare-3d-row">
          <div class="compare-col">
            <div class="col-header">
              <span class="col-tag mono">L·3D</span>
              <span class="col-label">{{ leftExpLabel }}</span>
            </div>
            <div class="panel3d-body">
              <Tumor3DViewer
                source="case"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedExpId"
                :crosshair="meshCrosshair"
                :modality="selectedModality"
                @update:crosshair="onMeshCrosshairUpdate"
                @meta="onMeshMeta"
              />
            </div>
          </div>
          <div class="compare-col">
            <div class="col-header">
              <span class="col-tag mono">R·3D</span>
              <span class="col-label">{{ rightExpLabel }}</span>
            </div>
            <div class="panel3d-body">
              <Tumor3DViewer
                source="case"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedRightExpId"
                :crosshair="meshCrosshair"
                :modality="selectedModality"
                @update:crosshair="onMeshCrosshairUpdate"
                @meta="onMeshMeta"
              />
            </div>
          </div>
        </div>

        <!-- 叠加控制 -->
        <OverlayControl
          v-model="overlayOpacity"
          v-model:showPrediction="showPrediction"
          v-model:modality="selectedModality"
        />
      </main>
    </div>

    <!-- AI 切片解读对话框（对比视图截图模式） -->
    <AiInterpretDialog
      v-model="aiDialogVisible"
      :image-data-url="aiImageDataUrl"
      :context-label="aiContextLabel"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue";
import ThumbnailGrid from "../components/viewer/ThumbnailGrid.vue";
import SliceViewer from "../components/viewer/SliceViewer.vue";
import DiffSliceViewer from "../components/viewer/DiffSliceViewer.vue";
import OverlayControl from "../components/viewer/OverlayControl.vue";
import Tumor3DViewer from "../components/viewer/Tumor3DViewer.vue";
import { fetchCases } from "../api/cases";
import { fetchExperiments } from "../api/experiments";
import type { Crosshair3, MeshHeader } from "../api/mesh";
import { useViewerStore } from "../stores/viewer";
import { useUiStore } from "../stores/ui";
import AnimatedNumber from "../components/primitives/AnimatedNumber.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import AiInterpretDialog from "../components/ai/AiInterpretDialog.vue";
import { MagicStick } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import type { Case, ExperimentWithMetric } from "../types";

const viewerStore = useViewerStore();
const uiStore = useUiStore();

// ---- 病例列表 ----
const cases = ref<Case[]>([]);
const casesLoading = ref(false);
const selectedCase = ref<Case | null>(null);

async function loadCases() {
  casesLoading.value = true;
  try {
    const res = await fetchCases("test", 1, 50);
    cases.value = res.items;
    if (res.items.length > 0 && !selectedCase.value) {
      selectedCase.value = res.items[0];
      viewerStore.setCase(res.items[0]);
    }
  } finally {
    casesLoading.value = false;
  }
}

function onSelectCase(c: Case) {
  selectedCase.value = c;
  viewerStore.setCase(c);
  sliceAxial.value = 64;
  sliceSagittal.value = 64;
  sliceCoronal.value = 64;
  // 新病例由 SliceViewer 自动居中 + 3D meta 提示重新播种
  meshSeeded.value = false;
}

// ---- 实验选择 ----
const experiments = ref<ExperimentWithMetric[]>([]);
const expLoading = ref(false);
const selectedExpId = ref("");
const selectedRightExpId = ref("");

async function loadExperiments() {
  expLoading.value = true;
  try {
    experiments.value = await fetchExperiments();
    if (experiments.value.length > 0) {
      selectedExpId.value = experiments.value[0].exp_id;
      // 默认右实验选第二个，便于直接对比
      if (experiments.value.length > 1) {
        selectedRightExpId.value = experiments.value[1].exp_id;
        viewerStore.rightExpId = selectedRightExpId.value;
      }
    }
  } finally {
    expLoading.value = false;
  }
}

function onExpChange(expId: string) {
  viewerStore.leftExpId = expId;
  // 若右实验与左实验相同，自动切到下一个不同的实验
  if (selectedRightExpId.value === expId) {
    const next = experiments.value.find((e) => e.exp_id !== expId);
    if (next) {
      selectedRightExpId.value = next.exp_id;
      viewerStore.rightExpId = next.exp_id;
    }
  }
}

function onRightExpChange(expId: string) {
  viewerStore.rightExpId = expId;
}

// 实验标签（用于对比列头）
const leftExpLabel = computed(() => {
  const exp = experiments.value.find((e) => e.exp_id === selectedExpId.value);
  return exp ? `${exp.exp_id} · ${exp.model_name}` : selectedExpId.value;
});
const rightExpLabel = computed(() => {
  const exp = experiments.value.find(
    (e) => e.exp_id === selectedRightExpId.value,
  );
  return exp ? `${exp.exp_id} · ${exp.model_name}` : selectedRightExpId.value;
});

// ---- 切片索引 ----
const sliceAxial = ref(64);
const sliceSagittal = ref(64);
const sliceCoronal = ref(64);

// ---- 真 3D 肿瘤面板 ----
// 三个切片索引向上汇总为体素坐标 crosshair 传给 3D；拖拽 3D 手柄时回写各自 ref
const show3d = ref(false);
const meshSeeded = ref(false);
const meshCrosshair = computed<Crosshair3>(() => ({
  axial: sliceAxial.value,
  coronal: sliceCoronal.value,
  sagittal: sliceSagittal.value,
}));

function onMeshCrosshairUpdate(next: Crosshair3) {
  sliceAxial.value = next.axial;
  sliceCoronal.value = next.coronal;
  sliceSagittal.value = next.sagittal;
}

function onMeshMeta(h: MeshHeader) {
  const clamp = (v: number, max: number) => Math.min(Math.max(0, v), Math.max(0, max - 1));
  if (!meshSeeded.value && h.hints) {
    // 首次加载用后端提示的中点初始化，避免落在空气层
    sliceAxial.value = h.hints.axial;
    sliceCoronal.value = h.hints.coronal;
    sliceSagittal.value = h.hints.sagittal;
    meshSeeded.value = true;
    return;
  }
  sliceAxial.value = clamp(sliceAxial.value, h.dims[0]);
  sliceCoronal.value = clamp(sliceCoronal.value, h.dims[1]);
  sliceSagittal.value = clamp(sliceSagittal.value, h.dims[2]);
}

// ---- 叠加控制 ----
const overlayOpacity = ref(0.5);
const showPrediction = ref(true);
const selectedModality = ref("t1c");

// ---- 显示模式 ----
const viewMode = ref<"single" | "compare">("single");
const displayMode = ref<"all" | "axial" | "sagittal" | "coronal">("all");
// 对比视图实际使用的平面（displayMode 为 all 时回退到 axial）
const comparePlane = computed<"axial" | "sagittal" | "coronal">(() =>
  displayMode.value === "all" ? "axial" : displayMode.value
);

// ===== 对比视图 AI 解读 =====
const compareLeftViewer = ref<InstanceType<typeof SliceViewer> | null>(null);
const aiDialogVisible = ref(false);
const aiImageDataUrl = ref("");
const aiContextLabel = ref("");

function onCompareAiInterpret() {
  const snap = compareLeftViewer.value?.getSnapshot();
  if (!snap) {
    ElMessage.warning("切片尚未加载，无法解读");
    return;
  }
  aiImageDataUrl.value = snap;
  aiContextLabel.value = `对比视图 L（${leftExpLabel.value}）· ${comparePlane.value} · ${selectedModality.value}`;
  aiDialogVisible.value = true;
}
const showDiff = ref(true);

// 对比模式下当前激活平面的切片索引（左右同步）
const currentSliceIndex = computed(() => {
  if (displayMode.value === "axial") return sliceAxial.value;
  if (displayMode.value === "sagittal") return sliceSagittal.value;
  return sliceCoronal.value;
});

function onCompareSliceChange(val: number) {
  if (displayMode.value === "axial") sliceAxial.value = val;
  else if (displayMode.value === "sagittal") sliceSagittal.value = val;
  else sliceCoronal.value = val;
}

// 切换到对比模式时，若 displayMode 仍是 'all'，自动切到 'axial'
watch(viewMode, (v) => {
  if (v === "compare" && displayMode.value === "all") {
    displayMode.value = "axial";
  }
});

onMounted(() => {
  loadCases();
  loadExperiments();
});
</script>

<style scoped>
.viewer3d {
  display: flex;
  flex-direction: column;
  gap: var(--sp-5);
}

/* 页头 */
.page-masthead {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-5);
  padding-bottom: var(--sp-5);
  border-bottom: 1px solid var(--rule);
}

.page-eyebrow {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  margin-bottom: var(--sp-2);
}

.eyebrow-no {
  color: var(--accent);
  font-weight: 600;
}
.eyebrow-sep {
  color: var(--rule-strong);
}

.page-title {
  font-family: var(--font-display);
  font-size: var(--fs-display);
  font-weight: 600;
  color: var(--ink-1);
  line-height: var(--lh-tight);
  letter-spacing: var(--ls-display);
  margin-bottom: var(--sp-2);
}

.page-deck {
  font-family: var(--font-display);
  font-size: var(--fs-meta);
  font-style: italic;
  color: var(--ink-3);
  line-height: var(--lh-snug);
  max-width: 60ch;
}

.masthead-stat {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.stat-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
}

.stat-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-h1);
  color: var(--ink-1);
  font-weight: 500;
}

/* 主体两栏 */
.viewer-layout {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: var(--sp-4);
  align-items: stretch;
  /* 固定高度而非 min-height，确保子元素的 overflow-y 能生效 */
  height: calc(100vh - 280px);
  min-height: 480px;
}

/* 左侧边栏 */
.sidebar {
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
  min-height: 0; /* 关键：允许 flex 子项收缩，让内部 grid-scroll 滚动 */
}

.sidebar-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: var(--sp-3) var(--sp-4);
  border-bottom: 1px solid var(--rule);
  background: var(--surface-sunk);
}

.sidebar-eyebrow {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-3);
}

.sidebar-count {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-meta);
  color: var(--accent);
  font-weight: 500;
}

/* 右侧主区域 */
.main-area {
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  min-width: 0;
}

/* 工具栏 */
.toolbar {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  flex-wrap: wrap;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.toolbar-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  white-space: nowrap;
}

.toolbar-sep {
  width: 1px;
  height: 18px;
  background: var(--rule-strong);
}

.exp-id-tag {
  color: var(--ink-5);
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  margin-left: var(--sp-1);
}

.current-case {
  margin-left: auto;
}

.current-case-id {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-meta);
  color: var(--accent);
  font-weight: 500;
  letter-spacing: var(--ls-meta);
}

/* 快捷键提示条 */
.hint-strip {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-2) var(--sp-3);
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  flex-wrap: wrap;
}

.hint-eyebrow {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--accent);
  flex-shrink: 0;
}

.hint-item {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-3);
}

.kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 18px;
  padding: 0 5px;
  background: var(--surface);
  border: 1px solid var(--rule-strong);
  border-bottom-width: 2px;
  border-radius: var(--r-soft);
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--ink-2);
  line-height: 1;
}

/* 单实验工作区：左侧切片网格（+ 可选右侧 3D 面板） */
.single-workspace {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--sp-3);
  min-height: 0;
}

.single-workspace.with-3d {
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
}

.single-workspace > .viewer-grid {
  min-height: 0;
}

.panel3d {
  display: grid;
  grid-template-rows: auto 1fr;
  gap: var(--sp-2);
  min-width: 0;
  min-height: 0;
}

.panel3d-body {
  position: relative;
  min-height: 0;
}

.panel3d-body :deep(.tumor3d-viewer) {
  aspect-ratio: auto;
  height: 100%;
}

/* 双实验 3D 对比行：两块等宽面板 */
.compare-3d-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-3);
  margin-top: var(--sp-3);
}

.compare-3d-row .compare-col {
  min-width: 0;
}

.compare-3d-row .panel3d-body {
  height: clamp(300px, 40vh, 460px);
}

/* AI 解读工具栏里的 3D 开关靠右 */
.compare-toolbar .compare-3d-toggle {
  margin-left: auto;
}

/* 查看器网格 */
.viewer-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-3);
  min-height: 0;
}

.viewer-grid.single {
  grid-template-columns: 1fr;
}

.viewer-grid :deep(.focused) {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
}

/* 对比模式 AI 解读工具栏 */
.compare-toolbar {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-bottom: var(--sp-2);
}

.ai-interpret-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border: 1px solid var(--accent);
  border-radius: var(--r-soft);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
}

.ai-interpret-btn:hover {
  background: var(--accent);
  color: #ffffff;
}

.compare-toolbar-hint {
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

/* 双实验对比模式 */
.viewer-grid.compare-grid {
  grid-template-columns: repeat(2, 1fr);
}

.viewer-grid.compare-grid.with-diff {
  grid-template-columns: repeat(3, 1fr);
}

.compare-col {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  min-width: 0;
  min-height: 0;
}

.compare-col > :deep(.slice-viewer) {
  flex: 1;
  min-height: 0;
}

.col-header {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
  padding: var(--sp-1) var(--sp-2);
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
  flex-shrink: 0;
}

.col-tag {
  font-family: var(--font-mono);
  font-weight: 600;
  color: var(--accent);
  letter-spacing: var(--ls-meta);
  font-size: var(--fs-meta);
}

.col-label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink-1);
}

/* 响应式 */
@media (max-width: 1024px) {
  .viewer-layout {
    grid-template-columns: 1fr;
    /* 小屏下改为 auto 高度，让侧栏自然展开后再展示主区 */
    height: auto;
    min-height: 0;
  }
  /* 小屏下侧栏限高 360px 内部滚动，避免列表撑满整屏 */
  .sidebar {
    height: 360px;
    min-height: 0;
  }
  .viewer-grid {
    grid-template-columns: 1fr;
  }
  .single-workspace.with-3d {
    grid-template-columns: 1fr;
  }
  .viewer-grid.compare-grid,
  .viewer-grid.compare-grid.with-diff {
    grid-template-columns: 1fr;
  }
}
</style>
