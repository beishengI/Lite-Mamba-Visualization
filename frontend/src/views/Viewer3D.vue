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
          <span v-if="viewMode === 'compare'" class="toolbar-sep"></span>
          <template v-if="viewMode === 'compare'">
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

        <!-- 单实验模式工具行：切面选择 + AI 解读 + 3D 开关 -->
        <div v-if="viewMode === 'single'" class="compare-toolbar ai-toolbar">
          <div class="plane-picker" role="radiogroup" aria-label="选择要解读的切面">
            <span class="plane-picker-label">解读切面</span>
            <button
              v-for="p in PLANE_OPTIONS"
              :key="p"
              type="button"
              role="radio"
              :aria-checked="interpretPlane === p"
              class="plane-pick-btn"
              :class="{ active: interpretPlane === p }"
              @click="onPlanePick(p)"
            >
              {{ PLANE_TEXT[p] }}
            </button>
          </div>
          <button class="ai-interpret-btn ai-primary-cta" @click="onSingleAiInterpret">
            <el-icon :size="13"><MagicStick /></el-icon>
            <span>解读{{ PLANE_TEXT[interpretPlane] }}</span>
          </button>
          <span class="compare-toolbar-hint">选切面后点按钮，或直接点切片右上角「AI 解读」</span>
          <el-checkbox v-model="show3d" class="compare-3d-toggle">肿瘤 3D</el-checkbox>
        </div>

        <!-- 切片查看器网格 -->
        <!-- 单实验模式：原 3 视图布局；3D 面板与双实验一致，作为兄弟块置于下方 -->
        <div
          v-if="viewMode === 'single'"
          class="single-workspace"
        >
          <div class="viewer-grid" :class="{ single: displayMode !== 'all' }">
            <div class="slice-slot" :class="{ 'is-active': interpretPlane === 'axial' }">
              <SliceViewer
                ref="singleAxialViewer"
                v-if="displayMode === 'all' || displayMode === 'axial'"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedExpId"
                plane="axial"
                :sliceIndex="sliceAxial"
                :opacity="overlayOpacity"
                :showPrediction="showPrediction"
                :modality="selectedModality"
                @update:sliceIndex="sliceAxial = $event"
                @activate="onPlaneActivate"
                :class="{ focused: displayMode === 'axial' }"
              />
              <button
                v-if="displayMode === 'all'"
                type="button"
                class="slice-ai-chip"
                :class="{ active: interpretPlane === 'axial' }"
                title="用 AI 解读这张横断面切片"
                @click.stop="onSliceAiClick('axial')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
            <div class="slice-slot" :class="{ 'is-active': interpretPlane === 'sagittal' }">
              <SliceViewer
                ref="singleSagittalViewer"
                v-if="displayMode === 'all' || displayMode === 'sagittal'"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedExpId"
                plane="sagittal"
                :sliceIndex="sliceSagittal"
                :opacity="overlayOpacity"
                :showPrediction="showPrediction"
                :modality="selectedModality"
                @update:sliceIndex="sliceSagittal = $event"
                @activate="onPlaneActivate"
                :class="{ focused: displayMode === 'sagittal' }"
              />
              <button
                v-if="displayMode === 'all'"
                type="button"
                class="slice-ai-chip"
                :class="{ active: interpretPlane === 'sagittal' }"
                title="用 AI 解读这张矢状面切片"
                @click.stop="onSliceAiClick('sagittal')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
            <div class="slice-slot" :class="{ 'is-active': interpretPlane === 'coronal' }">
              <SliceViewer
                ref="singleCoronalViewer"
                v-if="displayMode === 'all' || displayMode === 'coronal'"
                :caseId="selectedCase?.case_id ?? ''"
                :expId="selectedExpId"
                plane="coronal"
                :sliceIndex="sliceCoronal"
                :opacity="overlayOpacity"
                :showPrediction="showPrediction"
                :modality="selectedModality"
                @update:sliceIndex="sliceCoronal = $event"
                @activate="onPlaneActivate"
                :class="{ focused: displayMode === 'coronal' }"
              />
              <button
                v-if="displayMode === 'all'"
                type="button"
                class="slice-ai-chip"
                :class="{ active: interpretPlane === 'coronal' }"
                title="用 AI 解读这张冠状面切片"
                @click.stop="onSliceAiClick('coronal')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
          </div>

        </div>

        <!-- 单实验 3D 面板：与双实验 .compare-3d-row 同构，置于切片下方，随 main-area 滚动 -->
        <aside v-if="viewMode === 'single' && show3d" ref="panel3dRef" class="panel3d">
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

        <!-- 双实验对比模式：左 | 右 (| 差异) -->
        <div
          v-if="viewMode === 'compare'"
          class="compare-toolbar"
        >
          <button
            class="ai-interpret-btn ai-compare-btn"
            @click="onCompareAiInterpretPair"
          >
            <el-icon :size="13"><MagicStick /></el-icon>
            <span>AI 对比解读</span>
          </button>
          <span class="compare-toolbar-hint">同时截取 L/R 两侧当前切片，由 qwen4-35b-a3b 对比分析两个模型的分割结果</span>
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
              ref="compareRightViewer"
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

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from "vue";
import ThumbnailGrid from "../components/viewer/ThumbnailGrid.vue";
import SliceViewer from "../components/viewer/SliceViewer.vue";
import DiffSliceViewer from "../components/viewer/DiffSliceViewer.vue";
import OverlayControl from "../components/viewer/OverlayControl.vue";
import Tumor3DViewer from "../components/viewer/Tumor3DViewer.vue";
import { fetchCases, fetchSlice } from "../api/cases";
import { renderSliceToDataUrl } from "../utils/sliceRender";
import { fetchExperiments } from "../api/experiments";
import type { Crosshair3, MeshHeader } from "../api/mesh";
import { useViewerStore } from "../stores/viewer";
import { useUiStore } from "../stores/ui";
import AnimatedNumber from "../components/primitives/AnimatedNumber.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import { useAssistantStore } from "../stores/assistant";
import { MagicStick } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import type { Case, ExperimentWithMetric } from "../types";

const viewerStore = useViewerStore();
const uiStore = useUiStore();
const assistant = useAssistantStore();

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
// 打开 3D 面板时把它滚入可视区，避免面板在滚动区下方只露出半截
const panel3dRef = ref<HTMLElement | null>(null);
watch(show3d, (v) => {
  if (!v) return;
  nextTick(() => {
    panel3dRef.value?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
});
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

// ===== AI 解读 =====
// 单实验模式：三个平面的 viewer 引用（截图当前激活平面）
const singleAxialViewer = ref<InstanceType<typeof SliceViewer> | null>(null)
const singleSagittalViewer = ref<InstanceType<typeof SliceViewer> | null>(null)
const singleCoronalViewer = ref<InstanceType<typeof SliceViewer> | null>(null)
// 对比模式：左右 viewer 引用（同时截取两图做对比解读）
const compareLeftViewer = ref<InstanceType<typeof SliceViewer> | null>(null);
const compareRightViewer = ref<InstanceType<typeof SliceViewer> | null>(null);
// 悬浮助手切片翻页时使用的当前切面（单图模式）
const aiSinglePlane = ref<"axial" | "sagittal" | "coronal">("axial");

const PLANE_TEXT: Record<string, string> = {
  axial: "横断面",
  sagittal: "矢状面",
  coronal: "冠状面",
};

/** 截图长边限制 768px 后重新编码，控制双图 base64 载荷体积 */
async function downscaleDataUrl(url: string, maxSide = 768): Promise<string> {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
      if (scale >= 1) return resolve(url);
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      canvas.getContext("2d")?.drawImage(img, 0, 0, canvas.width, canvas.height);
      resolve(canvas.toDataURL("image/png"));
    };
    img.onerror = () => resolve(url);
    img.src = url;
  });
}

// 三视图模式下"当前切面"= 最近悬停/点击/选择的视图（默认横断面），供 AI 解读定位
const PLANE_OPTIONS = ["axial", "sagittal", "coronal"] as const;
const activePlane = ref<"axial" | "sagittal" | "coronal">("axial");
function onPlaneActivate(plane: "axial" | "sagittal" | "coronal") {
  if (plane === "axial" || plane === "sagittal" || plane === "coronal") activePlane.value = plane;
}
/** 点击切面分段按钮：选中该切面；单视图模式下同步切换显示切面 */
function onPlanePick(plane: "axial" | "sagittal" | "coronal") {
  activePlane.value = plane;
  if (displayMode.value !== "all") displayMode.value = plane;
}
/** 点击切片右上角快捷按钮：选中并立即解读该切面 */
function onSliceAiClick(plane: "axial" | "sagittal" | "coronal") {
  activePlane.value = plane;
  onSingleAiInterpret();
}
const interpretPlane = computed<"axial" | "sagittal" | "coronal">(() =>
  displayMode.value === "all" ? activePlane.value : (displayMode.value as "axial" | "sagittal" | "coronal")
);

/** 单实验模式：截取当前激活平面的切片画面，交给 qwen4-35b-a3b 解读 */
function onSingleAiInterpret() {
  const plane = interpretPlane.value;
  const viewer =
    plane === "axial"
      ? singleAxialViewer.value
      : plane === "sagittal"
        ? singleSagittalViewer.value
        : singleCoronalViewer.value;
  const snap = viewer?.getSnapshot();
  if (!snap) {
    ElMessage.warning("切片尚未加载，无法解读");
    return;
  }
  aiSinglePlane.value = plane;
  const index =
    plane === "axial"
      ? sliceAxial.value
      : plane === "sagittal"
        ? sliceSagittal.value
        : sliceCoronal.value;
  assistant.startSliceInterpretation({
    kind: "image",
    imageDataUrl: snap,
    contextLabel: `${leftExpLabel.value} · ${PLANE_TEXT[plane]} · ${selectedModality.value}`,
    index,
    sliceTotal: viewer?.totalSlices ?? 0,
    fetchSliceImage: fetchAiSliceImage,
  });
}

/** AI 弹窗内切片切换（单图模式）：按当前叠加设置合成目标切片图像 */
async function fetchAiSliceImage(index: number) {
  const data = await fetchSlice(
    selectedCase.value?.case_id ?? "",
    selectedExpId.value,
    aiSinglePlane.value,
    index,
    selectedModality.value
  );
  return {
    src:
      renderSliceToDataUrl(data, {
        opacity: overlayOpacity.value,
        showPrediction: showPrediction.value,
      }) ?? "",
    total: data.total_slices,
  };
}

/** AI 弹窗内切片切换（对比模式）：同时合成 L/R 双模型目标切片 */
async function fetchAiCompareImage(index: number) {
  const plane = comparePlane.value;
  const renderOpts = {
    opacity: overlayOpacity.value,
    showPrediction: showPrediction.value,
  };
  const [ld, rd] = await Promise.all([
    fetchSlice(
      selectedCase.value?.case_id ?? "",
      selectedExpId.value,
      plane,
      index,
      selectedModality.value
    ),
    fetchSlice(
      selectedCase.value?.case_id ?? "",
      selectedRightExpId.value,
      plane,
      index,
      selectedModality.value
    ),
  ]);
  return {
    left: renderSliceToDataUrl(ld, renderOpts) ?? "",
    right: renderSliceToDataUrl(rd, renderOpts) ?? "",
    total: ld.total_slices,
    labels: {
      left: `${leftExpLabel.value} · ${plane} #${index + 1}`,
      right: `${rightExpLabel.value} · ${plane} #${index + 1}`,
    },
  };
}

async function onCompareAiInterpretPair() {
  const left = compareLeftViewer.value?.getSnapshot();
  const right = compareRightViewer.value?.getSnapshot();
  if (!left || !right) {
    ElMessage.warning("左/右切片尚未加载完成，无法对比解读");
    return;
  }
  // 缩图后再进入对话框，避免多图请求载荷过大
  const [l, r] = await Promise.all([
    downscaleDataUrl(left),
    downscaleDataUrl(right),
  ]);
  assistant.startSliceInterpretation({
    kind: "compare",
    compareDataUrls: { left: l, right: r },
    compareLabels: {
      left: `${leftExpLabel.value} · ${comparePlane.value} #${currentSliceIndex.value + 1}`,
      right: `${rightExpLabel.value} · ${comparePlane.value} #${currentSliceIndex.value + 1}`,
    },
    index: currentSliceIndex.value,
    sliceTotal: compareLeftViewer.value?.totalSlices ?? 0,
    fetchCompareImage: fetchAiCompareImage,
  });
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
  /* viewer-layout 为固定高度：开启 3D 面板后内容上下堆叠会超出该高度，
     改为区域内部滚动，避免溢出内容侵入页脚造成底部遮盖与滚动错位 */
  min-height: 0;
  overflow-y: auto;
  scrollbar-width: thin;
}

.main-area::-webkit-scrollbar {
  width: 8px;
}

.main-area::-webkit-scrollbar-thumb {
  background: var(--rule-strong);
  border-radius: 4px;
}

.main-area::-webkit-scrollbar-track {
  background: transparent;
}

/* 主区为 flex 纵向容器，高度固定（.viewer-layout 决定）。
   让所有直接子项不参与 flex 收缩，按内容自然高度排布；
   总高超出由 overflow-y:auto 承载滚动，避免任一块被压扁后内容溢出覆盖相邻块 */
.main-area > * {
  flex-shrink: 0;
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

/* 单实验工作区：切片网格在上，3D 面板居下全宽（上下排布，
   避免左右布局在小屏上挤压 3D 视图导致模型被裁剪）。
   注意：不能设 flex:1 + min-height:0 —— 开启 3D 面板后 .main-area 高度固定，
   flex 会把本容器压缩到 0，而切片画布 aspect-ratio:1 无法被压缩，溢出后覆盖
   下方的 3D 面板与底部操作栏，造成重叠。改为跟随内容高度，由 .main-area 滚动。 */
.single-workspace {
  display: grid;
  grid-template-columns: 1fr;
  gap: var(--sp-3);
}

/* 单实验 3D 面板：切片下方的兄弟块，规格与 .compare-3d-row 完全一致
   （margin-top 分隔 + 固定高画布），靠 main-area 滚动，不会叠压切片 */
.panel3d {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: var(--sp-2);
  min-width: 0;
  min-height: 0;
  margin-top: var(--sp-3);
}

.panel3d-body {
  position: relative;
  /* 3D 画布高度：原 300~460px 在桌面屏上模型偏小、视角局促；
     提高后可完整展示颅骨/肿瘤层次，配合组件内全屏按钮获得更大视野 */
  height: clamp(380px, 56vh, 640px);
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

/* AI 解读工具栏里的 3D 开关靠右 */
.compare-toolbar .compare-3d-toggle {
  margin-left: auto;
}

/* 查看器网格 */
/* flex: 1 1 auto —— 基础尺寸取内容高度，有剩余空间才填满，
   避免开启 3D 面板后作为 .main-area 直接子项被塌缩到 0（切片压没） */
.viewer-grid {
  flex: 1 1 auto;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-3);
}

.viewer-grid.single {
  grid-template-columns: 1fr;
}

.viewer-grid :deep(.focused) {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
}

/* ===== 切面选择 + 切片快捷解读 ===== */
.ai-toolbar {
  flex-wrap: wrap;
  row-gap: var(--sp-2);
}

.plane-picker {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
}

.plane-picker-label {
  padding: 0 6px 0 8px;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
}

.plane-pick-btn {
  padding: 4px 12px;
  border: 1px solid transparent;
  border-radius: var(--r-subtle);
  background: transparent;
  color: var(--ink-3);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
}

.plane-pick-btn:hover {
  color: var(--accent-ink);
  background: var(--accent-soft);
}

.plane-pick-btn.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

.ai-primary-cta {
  background: var(--accent);
  color: #ffffff;
  border-color: var(--accent);
}

.ai-primary-cta:hover {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
  color: #ffffff;
}

.slice-slot {
  position: relative;
  min-width: 0;
}

.slice-slot.is-active :deep(.slice-viewer) {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
}

.slice-ai-chip {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--accent);
  border-radius: var(--r-pill, 999px);
  background: rgba(250, 248, 244, 0.92);
  color: var(--accent-ink);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  opacity: 0.88;
  transition: all var(--t-fast);
}

.slice-ai-chip:hover,
.slice-ai-chip.active {
  background: var(--accent);
  color: #ffffff;
  opacity: 1;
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

/* 对比解读：软底描边变体，与单图解读按钮区分 */
.ai-interpret-btn.ai-compare-btn {
  background: var(--accent-soft);
  color: var(--accent-ink);
}

.ai-interpret-btn.ai-compare-btn:hover {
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
  .viewer-grid.compare-grid,
  .viewer-grid.compare-grid.with-diff {
    grid-template-columns: 1fr;
  }
}
</style>
