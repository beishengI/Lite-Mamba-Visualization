<template>
  <div class="sample-test">
    <!-- 期刊式页头 -->
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">03</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">在线推理</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="在线推理"
            :char-stagger="55"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          上传 MRI 影像，调用训练好的 Lite-Mamba 模型完成在线分割推理，
          以三视图叠加查看分割结果与体积统计。
        </p>
      </div>
    </header>

    <!-- 工序指引（行内排版，非 alert 卡） -->
    <aside class="workflow-strip">
      <span class="workflow-eyebrow">操作流程</span>
      <ol v-if="uiStore.enhanced" class="workflow-list">
        <StaggerReveal
          :stagger="80"
          :duration="450"
          :initial-delay="100"
          :threshold="0.1"
          tag="div"
          class="workflow-cascade"
          from="left"
        >
          <li v-for="(step, i) in workflowSteps" :key="i" class="workflow-step">
            <span class="step-no mono">{{ step.no }}</span>
            <span class="step-text" v-html="step.html"></span>
          </li>
        </StaggerReveal>
      </ol>
      <ol v-else class="workflow-list">
        <li v-for="(step, i) in workflowSteps" :key="i">
          <span class="step-no mono">{{ step.no }}</span>
          <span v-html="step.html"></span>
        </li>
      </ol>
    </aside>

    <!-- 上传 & 状态区域 -->
    <section class="article-sections">
      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">01</span>
          <div class="section-titles">
            <h2 class="section-title">输入与推理状态</h2>
            <p class="section-desc">选择输入源并实时查看推理进度</p>
          </div>
        </header>
        <div class="section-body io-grid">
          <!-- 左：上传 -->
          <div class="upload-pane">
            <el-upload
              ref="uploadRef"
              class="sample-upload"
              :class="{ uploading }"
              drag
              :auto-upload="false"
              :show-file-list="false"
              :on-change="handleFileChange"
              :disabled="uploading"
              accept=".nii.gz,.npz"
            >
              <template v-if="uploading">
                <el-icon class="upload-icon is-loading"><Loading /></el-icon>
                <div class="el-upload__text">
                  正在上传 <strong class="mono">{{ uploadedFileName }}</strong
                  >...
                </div>
              </template>
              <template v-else>
                <UploadIllustration :size="200" />
                <div class="el-upload__text">
                  将文件拖拽到此处，或 <em>点击上传</em>
                </div>
              </template>
              <template #tip>
                <div class="el-upload__tip">支持 .nii.gz / .npz 格式</div>
              </template>
            </el-upload>

            <!-- 已选文件预览 -->
            <div v-if="uploadedFileName && !uploading" class="file-preview">
              <el-icon :size="14"><Document /></el-icon>
              <span class="file-name mono">{{ uploadedFileName }}</span>
              <button
                v-if="status === 'failed' || status === ''"
                class="file-clear"
                @click="
                  uploadedFileName = '';
                  lastFailedFile = null;
                "
                aria-label="清除文件选择"
              >
                <el-icon :size="12"><Close /></el-icon>
              </button>
            </div>
          </div>

          <!-- 右：推理状态 -->
          <div class="status-pane">
            <div v-if="!predictionId && !uploading" class="status-empty">
              <span class="status-empty-text">请上传文件开始推理</span>
            </div>

            <div v-else-if="uploading" class="status-content">
              <div class="status-row">
                <span class="status-label">当前阶段</span>
                <el-tag type="info" effect="plain" size="small"
                  >1 / 3 · 上传</el-tag
                >
              </div>
              <div class="status-message">
                正在上传 <strong class="mono">{{ uploadedFileName }}</strong>
                <span v-if="uploadedFileSize">（{{ uploadedFileSize }}）</span
                >...
              </div>
              <div class="status-hint">大文件可能需要数十秒，请勿关闭页面</div>
            </div>

            <div v-else class="status-content">
              <div class="status-row">
                <span class="status-label">当前阶段</span>
                <el-tag :type="statusTagType" effect="plain" size="small">
                  {{ stageLabel }}
                </el-tag>
              </div>

              <div v-if="uiStore.enhanced" class="progress-with-num">
                <el-progress
                  :percentage="progress"
                  :status="progressStatus"
                  :stroke-width="10"
                  style="flex: 1"
                />
                <span class="progress-num mono">
                  <AnimatedNumber
                    :value="progress"
                    :decimals="0"
                    :duration="600"
                    :group="false"
                  />%
                </span>
              </div>
              <el-progress
                v-else
                :percentage="progress"
                :status="progressStatus"
                :stroke-width="10"
                style="margin: var(--sp-3) 0"
              />

              <div
                v-if="friendlyMessage"
                class="status-message"
                :class="{ 'status-failed': status === 'failed' }"
              >
                {{ friendlyMessage }}
              </div>

              <!-- 失败时显示重试与取消按钮 -->
              <div
                v-if="status === 'failed' && lastFailedFile"
                class="status-actions"
              >
                <MagneticButton size="small" primary @click="retryUpload">
                  <el-icon :size="12"><RefreshRight /></el-icon>
                  <span>重试</span>
                </MagneticButton>
                <MagneticButton size="small" @click="cancelInference"
                  >取消</MagneticButton
                >
              </div>

              <!-- 进行中也可取消 -->
              <div
                v-else-if="status === 'processing' || status === 'pending'"
                class="status-actions"
              >
                <MagneticButton size="small" @click="cancelInference"
                  >取消推理</MagneticButton
                >
              </div>

              <div v-if="elapsedTime > 0" class="status-row">
                <span class="status-label">已耗时</span>
                <span class="status-value mono"
                  >{{ elapsedTime.toFixed(1) }}s</span
                >
              </div>

              <div v-if="predictionStats" class="status-row">
                <span class="status-label">分割统计</span>
                <span class="status-value mono">
                  TC {{ (predictionStats.tc_ratio * 100).toFixed(1) }}% / WT
                  {{ (predictionStats.wt_ratio * 100).toFixed(1) }}% / ET
                  {{ (predictionStats.et_ratio * 100).toFixed(1) }}%
                </span>
              </div>
            </div>
          </div>
        </div>
      </article>

      <!-- 可视化结果 -->
      <article v-if="isCompleted" class="section">
        <header class="section-head">
          <span class="section-no mono">02</span>
          <div class="section-titles">
            <h2 class="section-title">三视图切片查看</h2>
            <p class="section-desc">滚轮浏览切片，调节叠加透明度与 MRI 模态</p>
          </div>
          <div class="viewer-controls">
            <span class="control-label">透明度</span>
            <el-slider
              v-model="overlayOpacity"
              :min="0"
              :max="1"
              :step="0.05"
              :show-tooltip="false"
              style="width: 100px"
            />
            <span class="control-value mono"
              >{{ (overlayOpacity * 100).toFixed(0) }}%</span
            >
            <span class="control-sep"></span>
            <span class="control-label">MRI 模态</span>
            <el-select
              v-model="selectedModality"
              size="small"
              style="width: 140px"
            >
              <el-option label="T1 原生" value="t1n" />
              <el-option label="T1 对比增强" value="t1c" />
              <el-option label="T2 FLAIR" value="t2f" />
              <el-option label="T2 加权" value="t2w" />
            </el-select>
            <span class="control-sep"></span>
            <el-checkbox v-model="show3d">肿瘤 3D</el-checkbox>
            <button
              class="ai-inline-btn"
              type="button"
              :disabled="!predictionId"
              @click="onAiHeaderClick"
            >
              <el-icon :size="13"><MagicStick /></el-icon>
              <span>AI 解读当前切片</span>
            </button>
          </div>
        </header>
        <div class="section-body">
          <div class="viewer-grid">
            <div class="viewer-cell" @wheel.prevent="onWheel('axial', $event)">
              <canvas
                v-show="sliceDataAxial"
                ref="canvasAxial"
                class="slice-canvas"
              />
              <div v-if="!sliceDataAxial" class="cell-placeholder">
                <span>等待推理结果...</span>
              </div>
              <div v-else class="slice-info-bar">
                <span class="slice-plane-badge">横断面 Axial</span>
                <span class="slice-index-text mono"
                  >{{ sliceAxial + 1 }} / {{ totalSlicesAxial }}</span
                >
              </div>
              <button
                v-if="isCompleted"
                class="slice-ai-chip"
                type="button"
                title="用 AI 解读这张横断面切片"
                @click.stop="openSliceAssistantFor('axial')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
            <div
              class="viewer-cell"
              @wheel.prevent="onWheel('sagittal', $event)"
            >
              <canvas
                v-show="sliceDataSagittal"
                ref="canvasSagittal"
                class="slice-canvas"
              />
              <div v-if="!sliceDataSagittal" class="cell-placeholder">
                <span>等待推理结果...</span>
              </div>
              <div v-else class="slice-info-bar">
                <span class="slice-plane-badge">矢状面 Sagittal</span>
                <span class="slice-index-text mono"
                  >{{ sliceSagittal + 1 }} / {{ totalSlicesSagittal }}</span
                >
              </div>
              <button
                v-if="isCompleted"
                class="slice-ai-chip"
                type="button"
                title="用 AI 解读这张矢状面切片"
                @click.stop="openSliceAssistantFor('sagittal')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
            <div
              class="viewer-cell"
              @wheel.prevent="onWheel('coronal', $event)"
            >
              <canvas
                v-show="sliceDataCoronal"
                ref="canvasCoronal"
                class="slice-canvas"
              />
              <div v-if="!sliceDataCoronal" class="cell-placeholder">
                <span>等待推理结果...</span>
              </div>
              <div v-else class="slice-info-bar">
                <span class="slice-plane-badge">冠状面 Coronal</span>
                <span class="slice-index-text mono"
                  >{{ sliceCoronal + 1 }} / {{ totalSlicesCoronal }}</span
                >
              </div>
              <button
                v-if="isCompleted"
                class="slice-ai-chip"
                type="button"
                title="用 AI 解读这张冠状面切片"
                @click.stop="openSliceAssistantFor('coronal')"
              >
                <el-icon :size="12"><MagicStick /></el-icon>
                <span>AI 解读</span>
              </button>
            </div>
          </div>

          <!-- 切片索引滑块（横断面） -->
          <div v-if="isCompleted" class="slice-slider-row">
            <span class="slider-label">横断面</span>
            <el-slider
              :modelValue="sliceAxial"
              @update:modelValue="onSliceChange('axial', $event)"
              :min="0"
              :max="Math.max(0, totalSlicesAxial - 1)"
              :show-tooltip="false"
              class="slice-slider"
            />
            <span class="slider-value mono"
              >{{ sliceAxial + 1 }}/{{ totalSlicesAxial }}</span
            >
            <span class="slider-sep"></span>
            <span class="slider-label">矢状面</span>
            <el-slider
              :modelValue="sliceSagittal"
              @update:modelValue="onSliceChange('sagittal', $event)"
              :min="0"
              :max="Math.max(0, totalSlicesSagittal - 1)"
              :show-tooltip="false"
              class="slice-slider"
            />
            <span class="slider-value mono"
              >{{ sliceSagittal + 1 }}/{{ totalSlicesSagittal }}</span
            >
            <span class="slider-sep"></span>
            <span class="slider-label">冠状面</span>
            <el-slider
              :modelValue="sliceCoronal"
              @update:modelValue="onSliceChange('coronal', $event)"
              :min="0"
              :max="Math.max(0, totalSlicesCoronal - 1)"
              :show-tooltip="false"
              class="slice-slider"
            />
            <span class="slider-value mono"
              >{{ sliceCoronal + 1 }}/{{ totalSlicesCoronal }}</span
            >
          </div>

          <!-- 行内图例 -->
          <aside class="region-legend">
            <span class="legend-eyebrow">肿瘤区域</span>
            <span class="legend-item">
              <span
                class="legend-dot"
                :style="{ background: 'var(--region-ncr)' }"
              ></span>
              NCR/NET
            </span>
            <span class="legend-item">
              <span
                class="legend-dot"
                :style="{ background: 'var(--region-edema)' }"
              ></span>
              Edema
            </span>
            <span class="legend-item">
              <span
                class="legend-dot"
                :style="{ background: 'var(--region-et)' }"
              ></span>
              ET
            </span>
          </aside>

          <!-- 真 3D 肿瘤表面网格（与上方滑块双向联动） -->
          <div v-if="show3d && predictionId" class="t3d-block">
            <div class="t3d-head">
              <span class="col-tag mono">3D</span>
              <span class="t3d-head-text">
                肿瘤表面网格 · 与上方切片滑块双向联动，拖拽彩色平面可裁剪
              </span>
            </div>
            <div class="t3d-canvas-wrap">
              <Tumor3DViewer
                source="prediction"
                :predictionId="predictionId"
                :crosshair="meshCrosshair"
                :modality="selectedModality"
                @update:crosshair="onMeshCrosshairUpdate"
                @meta="onMeshMeta"
              />
            </div>
          </div>
        </div>
      </article>

      <!-- 体积统计 -->
      <article v-if="isCompleted && predictionStats" class="section">
        <header class="section-head">
          <span class="section-no mono">03</span>
          <div class="section-titles">
            <h2 class="section-title">分割区域体积占比</h2>
            <p class="section-desc">
              基于推理结果统计各肿瘤子区域在脑体积中的占比
            </p>
          </div>
        </header>
        <div class="section-body">
          <!-- 数字统计：即使不看饼图也能直接读到各区域体素与占比 -->
          <div v-if="predictionStats" class="stats-numbers">
            <div class="stat-cell">
              <span class="stat-dot" style="background: var(--region-edema)"></span>
              <div class="stat-text">
                <span class="stat-name">WT 全瘤</span>
                <span class="stat-value mono"
                  >{{ predictionStats.wt_voxels.toLocaleString() }} 体素 ·
                  {{ (predictionStats.wt_ratio * 100).toFixed(2) }}%</span
                >
              </div>
            </div>
            <div class="stat-cell">
              <span class="stat-dot" style="background: var(--region-ncr)"></span>
              <div class="stat-text">
                <span class="stat-name">TC 肿瘤核心</span>
                <span class="stat-value mono"
                  >{{ predictionStats.tc_voxels.toLocaleString() }} 体素 ·
                  {{ (predictionStats.tc_ratio * 100).toFixed(2) }}%</span
                >
              </div>
            </div>
            <div class="stat-cell">
              <span class="stat-dot" style="background: var(--region-et)"></span>
              <div class="stat-text">
                <span class="stat-name">ET 增强肿瘤</span>
                <span class="stat-value mono"
                  >{{ predictionStats.et_voxels.toLocaleString() }} 体素 ·
                  {{ (predictionStats.et_ratio * 100).toFixed(2) }}%</span
                >
              </div>
            </div>
          </div>
          <div class="stats-chart-wrapper">
            <LazyChart :option="pieOption" height="280" />
          </div>
        </div>
      </article>

      <!-- 下载推理结果 -->
      <article v-if="isCompleted" class="section">
        <header class="section-head">
          <span class="section-no mono">04</span>
          <div class="section-titles">
            <h2 class="section-title">下载推理结果</h2>
            <p class="section-desc">
              导出分割标签、切片快照与体积统计，便于离线分析或论文引用
            </p>
          </div>
        </header>
        <div class="section-body">
          <div class="download-grid">
            <!-- NIfTI 标签图 -->
            <div class="download-card">
              <div class="card-head">
                <span class="card-format mono">.nii.gz</span>
                <span class="card-title">分割标签图</span>
              </div>
              <p class="card-desc">
                完整 3D 分割结果，标签值 1=NCR/NET、2=Edema、3=ET。可用 ITK-SNAP
                / 3D Slicer 打开。
              </p>
              <button
                class="download-btn"
                :disabled="downloading.nii"
                @click="onDownloadNii"
              >
                <el-icon :size="14">
                  <component :is="downloading.nii ? 'Loading' : 'Download'" />
                </el-icon>
                <span>{{ downloading.nii ? "生成中..." : "下载 NIfTI" }}</span>
              </button>
            </div>

            <!-- PNG 切片快照 -->
            <div class="download-card">
              <div class="card-head">
                <span class="card-format mono">.png</span>
                <span class="card-title">切片快照</span>
              </div>
              <p class="card-desc">
                当前切面与切片索引的 MRI +
                分割叠加图，含颜色图例，便于论文配图。
              </p>
              <div class="snapshot-controls">
                <el-select
                  v-model="snapshotPlane"
                  size="small"
                  style="width: 110px"
                >
                  <el-option label="横断面 Axial" value="axial" />
                  <el-option label="矢状面 Sagittal" value="sagittal" />
                  <el-option label="冠状面 Coronal" value="coronal" />
                </el-select>
                <button
                  class="download-btn"
                  :disabled="downloading.png"
                  @click="onDownloadPng"
                >
                  <el-icon :size="14">
                    <component :is="downloading.png ? 'Loading' : 'Download'" />
                  </el-icon>
                  <span>{{ downloading.png ? "生成中..." : "下载 PNG" }}</span>
                </button>
                <button
                  class="download-btn ai-btn"
                  :disabled="!predictionId"
                  @click="onAiHeaderClick"
                >
                  <el-icon :size="14"><MagicStick /></el-icon>
                  <span>AI 解读此切片</span>
                </button>
              </div>
            </div>

            <!-- CSV 统计 -->
            <div class="download-card">
              <div class="card-head">
                <span class="card-format mono">.csv</span>
                <span class="card-title">体积统计</span>
              </div>
              <p class="card-desc">
                TC / WT / ET 的体素数与占比、推理来源标记，UTF-8 BOM 兼容
                Excel。
              </p>
              <button
                class="download-btn"
                :disabled="downloading.csv"
                @click="onDownloadCsv"
              >
                <el-icon :size="14">
                  <component :is="downloading.csv ? 'Loading' : 'Download'" />
                </el-icon>
                <span>{{ downloading.csv ? "生成中..." : "下载 CSV" }}</span>
              </button>
            </div>
          </div>
        </div>
      </article>
    </section>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onBeforeUnmount } from "vue";
import {
  Loading,
  Document,
  Close,
  RefreshRight,
  MagicStick,
} from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { use } from "echarts/core";
import { PieChart } from "echarts/charts";
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import {
  uploadSampleFile,
  getPredictionStatus,
  getPredictionSlice,
  downloadPredictionNii,
  downloadPredictionStats,
  downloadPredictionSnapshot,
  saveBlob,
} from "../api/predict";
import type { PredictionStatusResponse } from "../types";
import StaggerReveal from "../components/primitives/StaggerReveal.vue";
import AnimatedNumber from "../components/primitives/AnimatedNumber.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import LazyChart from "../components/primitives/LazyChart.vue";
import UploadIllustration from "../components/illustrations/UploadIllustration.vue";
import { useAssistantStore } from "../stores/assistant";
import Tumor3DViewer from "../components/viewer/Tumor3DViewer.vue";
import type { Crosshair3, MeshHeader } from "../api/mesh";
import { useUiStore } from "../stores/ui";

const uiStore = useUiStore();
const assistant = useAssistantStore();

/** 5 步工作流（用于 StaggerReveal 渐进浮现） */
const workflowSteps = [
  { no: "01", html: '上传 <span class="mono">.nii.gz / .npz</span> 文件' },
  { no: "02", html: "等待推理完成" },
  { no: "03", html: "三视图查看分割结果与原始影像叠加" },
  { no: "04", html: "查看肿瘤区域体积占比" },
  {
    no: "05",
    html: '下载 <span class="mono">.nii.gz / .png / .csv</span> 结果',
  },
];

use([
  PieChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  CanvasRenderer,
]);

// ===== 状态变量 =====
const predictionId = ref("");
const status = ref("");
const progress = ref(0);
const statusMessage = ref("");
const predictionStats = ref<PredictionStatusResponse["stats"] | null>(null);
const elapsedTime = ref(0);
// 上传/重试相关
const uploading = ref(false);
const uploadedFileName = ref("");
const uploadedFileSize = ref("");
const lastFailedFile = ref<File | null>(null);

let pollTimer: ReturnType<typeof setInterval> | null = null;
let startTime = 0;

// ===== 友好阶段提示 =====
// 把后端技术性 statusMessage 映射为面向用户的中文阶段描述
function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

const stageLabel = computed(() => {
  if (uploading.value) return "1 / 3 · 上传";
  if (status.value === "pending") return "2 / 3 · 排队";
  if (status.value === "processing") {
    if (progress.value < 30) return "2 / 3 · 加载模型";
    if (progress.value < 80) return "2 / 3 · 推理中";
    return "3 / 3 · 后处理";
  }
  if (status.value === "completed") return "3 / 3 · 完成";
  if (status.value === "failed") return "失败";
  return statusText.value;
});

// 把后端原始 message 翻译为友好文案；保留原文作为次要信息
const friendlyMessage = computed(() => {
  if (uploading.value) {
    return `正在上传 ${uploadedFileName.value}${uploadedFileSize.value ? "（" + uploadedFileSize.value + "）" : ""}...`;
  }
  if (status.value === "pending") {
    return "任务已提交，正在等待服务器处理...";
  }
  if (status.value === "processing") {
    if (progress.value < 30) return "正在加载分割模型与输入数据...";
    if (progress.value < 80) return "模型正在对影像进行分割推理...";
    return "正在生成分割结果与统计信息...";
  }
  if (status.value === "completed") {
    return "推理完成，可在下方查看三视图分割结果";
  }
  if (status.value === "failed") {
    // 失败时保留后端原始 detail，便于排查
    return statusMessage.value || "推理失败，请检查文件格式或重试";
  }
  return statusMessage.value;
});

// ===== 切片查看 =====
const canvasAxial = ref<HTMLCanvasElement | null>(null);
const canvasSagittal = ref<HTMLCanvasElement | null>(null);
const canvasCoronal = ref<HTMLCanvasElement | null>(null);
const sliceAxial = ref(64);
const sliceSagittal = ref(64);
const sliceCoronal = ref(64);
const totalSlicesAxial = ref(1);
const totalSlicesSagittal = ref(1);
const totalSlicesCoronal = ref(1);
const overlayOpacity = ref(0.5);
const selectedModality = ref("t1c");

// ---- 真 3D 肿瘤面板：三切片索引汇总为 crosshair，回写时复用 onSliceChange 触发画布重载 ----
const show3d = ref(false);
const meshSeededFor = ref("");
const meshCrosshair = computed<Crosshair3>(() => ({
  axial: sliceAxial.value,
  coronal: sliceCoronal.value,
  sagittal: sliceSagittal.value,
}));

function onMeshCrosshairUpdate(next: Crosshair3) {
  if (next.axial !== sliceAxial.value) onSliceChange("axial", next.axial);
  if (next.coronal !== sliceCoronal.value) onSliceChange("coronal", next.coronal);
  if (next.sagittal !== sliceSagittal.value) onSliceChange("sagittal", next.sagittal);
}

function onMeshMeta(h: MeshHeader) {
  // 每个预测结果首次加载时用后端提示的中点初始化，避免滑块落在空气层
  if (!h.hints || meshSeededFor.value === predictionId.value) return;
  onSliceChange("axial", h.hints.axial);
  onSliceChange("coronal", h.hints.coronal);
  onSliceChange("sagittal", h.hints.sagittal);
  meshSeededFor.value = predictionId.value;
}

const sliceDataAxial = ref<{
  prediction: number[][];
  ground_truth: number[][];
  mri?: number[][];
} | null>(null);
const sliceDataSagittal = ref<{
  prediction: number[][];
  ground_truth: number[][];
  mri?: number[][];
} | null>(null);
const sliceDataCoronal = ref<{
  prediction: number[][];
  ground_truth: number[][];
  mri?: number[][];
} | null>(null);

// ===== 下载相关 =====
const downloading = ref<{ nii: boolean; png: boolean; csv: boolean }>({
  nii: false,
  png: false,
  csv: false,
});
const snapshotPlane = ref<"axial" | "sagittal" | "coronal">("axial");

// ===== AI 切片解读（打开全局悬浮助手并注入切片上下文）=====
function openSliceAssistantFor(plane: "axial" | "sagittal" | "coronal") {
  snapshotPlane.value = plane;
  openSliceAssistant(plane);
}
function onAiHeaderClick() {
  openSliceAssistant();
}
function openSliceAssistant(planeArg?: "axial" | "sagittal" | "coronal") {
  if (!predictionId.value) return;
  const plane = planeArg || snapshotPlane.value;
  const index = currentSliceIndex(plane);
  const planeText =
    plane === "axial" ? "横断面" : plane === "sagittal" ? "矢状面" : "冠状面";
  const srcName = uploadedFileName.value.replace(/\.(nii\.gz|npz)$/i, "");
  assistant.startSliceInterpretation({
    kind: "prediction",
    predictionId: predictionId.value,
    plane,
    index,
    modality: selectedModality.value,
    contextLabel: `${srcName || "推理结果"} · ${planeText} · ${selectedModality.value} · 切片 #${index + 1}`,
  });
}

// ===== 颜色映射（用设计令牌中的肿瘤区域色） =====
const labelColors: Record<number, [number, number, number]> = {
  0: [255, 255, 255],
  1: [176, 52, 30], // var(--region-ncr) #B0341E
  2: [47, 122, 62], // var(--region-edema) #2F7A3E
  3: [40, 86, 160], // var(--region-et) #2856A0
};

function labelColor(label: number): [number, number, number] {
  return labelColors[label] ?? [255, 255, 255];
}

// ===== 计算属性 =====
const isCompleted = computed(() => status.value === "completed");
const isFailed = computed(() => status.value === "failed");

const statusTagType = computed(() => {
  if (status.value === "completed") return "success";
  if (status.value === "failed") return "danger";
  if (status.value === "processing") return "warning";
  return "info";
});

const statusText = computed(() => {
  const map: Record<string, string> = {
    pending: "排队中",
    processing: "推理中",
    completed: "已完成",
    failed: "失败",
  };
  return map[status.value] ?? status.value;
});

const progressStatus = computed(() => {
  if (isCompleted.value) return "success" as const;
  if (isFailed.value) return "exception" as const;
  return undefined;
});

// ===== 饼图配置（用设计令牌色） =====
const pieOption = computed(() => {
  if (!predictionStats.value) return {};
  const s = predictionStats.value;
  return {
    tooltip: { trigger: "item", formatter: "{b}: {d}%" },
    legend: {
      bottom: 10,
      left: "center",
      textStyle: {
        fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
        fontSize: 12,
        color: "#555555",
      },
    },
    series: [
      {
        type: "pie",
        radius: ["38%", "62%"],
        avoidLabelOverlap: true,
        itemStyle: { borderRadius: 2, borderColor: "#FFFFFF", borderWidth: 2 },
        label: {
          show: true,
          formatter: "{b}\n{d}%",
          fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
          fontSize: 12,
          color: "#2E2E2E",
        },
        data: [
          {
            value: s.tc_ratio,
            name: "TC (坏死核心)",
            itemStyle: { color: "#B0341E" },
          },
          {
            value: s.wt_ratio - s.tc_ratio - s.et_ratio,
            name: "Edema (水肿)",
            itemStyle: { color: "#2F7A3E" },
          },
          {
            value: s.et_ratio,
            name: "ET (增强肿瘤)",
            itemStyle: { color: "#2856A0" },
          },
        ].filter((d) => d.value > 0),
      },
    ],
  };
});

// ===== 文件上传处理 =====
async function handleFileChange(uploadFile: any) {
  const file = uploadFile.raw as File;
  if (!file) return;
  uploadedFileName.value = file.name;
  uploadedFileSize.value = formatFileSize(file.size);
  await runUpload(file);
}

// 实际执行上传（被 handleFileChange 与 retry 复用）
async function runUpload(file: File) {
  uploading.value = true;
  resetState();
  // 保留文件名展示（resetState 不会清空它，但保险起见）
  uploadedFileName.value = file.name;
  uploadedFileSize.value = formatFileSize(file.size);
  try {
    const res = await uploadSampleFile(file);
    predictionId.value = res.prediction_id;
    startTime = Date.now();
    lastFailedFile.value = null;
    startPolling();
  } catch (e: any) {
    statusMessage.value =
      "上传失败: " + (e?.response?.data?.detail || e.message);
    status.value = "failed";
    lastFailedFile.value = file;
  } finally {
    uploading.value = false;
  }
}

// 失败重试：用上次的文件再次上传
async function retryUpload() {
  if (!lastFailedFile.value) return;
  await runUpload(lastFailedFile.value);
}

// 取消当前推理（清状态，停止轮询）
function cancelInference() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
  resetState();
  statusMessage.value = "已取消";
  status.value = "failed";
}

// ===== 轮询逻辑 =====
function startPolling() {
  stopPolling();
  pollTimer = setInterval(async () => {
    elapsedTime.value = (Date.now() - startTime) / 1000;
    try {
      const res = await getPredictionStatus(predictionId.value);
      status.value = res.status;
      progress.value = Math.round(res.progress * 100);
      statusMessage.value = res.message || "";
      if (res.stats) predictionStats.value = res.stats;

      if (res.status === "completed") {
        stopPolling();
        progress.value = 100;
        await loadAllSlices();
      } else if (res.status === "failed") {
        stopPolling();
      }
    } catch (e: any) {
      stopPolling();
      status.value = "failed";
      statusMessage.value =
        "查询状态失败: " + (e?.response?.data?.detail || e.message);
    }
  }, 2000);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

// ===== 切片加载与渲染 =====
// 首次加载自动居中标记，避免初始 slice 64 落在空气层显示纯白
const autoCentered = ref<{
  axial: boolean;
  sagittal: boolean;
  coronal: boolean;
}>({
  axial: false,
  sagittal: false,
  coronal: false,
});
// 请求序号：每个切面独立序号，防止快速滚动时旧请求覆盖新请求
const requestSeqMap = { axial: 0, sagittal: 0, coronal: 0 };

async function loadAllSlices() {
  await Promise.all([
    loadSlice("axial", sliceAxial.value),
    loadSlice("sagittal", sliceSagittal.value),
    loadSlice("coronal", sliceCoronal.value),
  ]);
}

async function loadSlice(plane: string, index: number) {
  const planeKey = plane as "axial" | "sagittal" | "coronal";
  const seq = ++requestSeqMap[planeKey];
  try {
    const data = await getPredictionSlice(
      predictionId.value,
      plane,
      index,
      selectedModality.value,
    );
    // 竞态保护：若期间已有更新的请求，丢弃本次结果
    if (seq !== requestSeqMap[planeKey]) return;
    const total = data.total_slices;
    // 首次加载：若 sliceIndex 偏离中点过远则跳到中间切片
    if (!autoCentered.value[planeKey] && shouldAutoCenter(index, total)) {
      autoCentered.value[planeKey] = true;
      const center = Math.floor(total / 2);
      if (plane === "axial") sliceAxial.value = center;
      else if (plane === "sagittal") sliceSagittal.value = center;
      else sliceCoronal.value = center;
      // 递归加载中间切片
      return loadSlice(plane, center);
    }
    autoCentered.value[planeKey] = true;
    if (plane === "axial") {
      sliceDataAxial.value = data;
      totalSlicesAxial.value = total;
    } else if (plane === "sagittal") {
      sliceDataSagittal.value = data;
      totalSlicesSagittal.value = total;
    } else {
      sliceDataCoronal.value = data;
      totalSlicesCoronal.value = total;
    }
    await nextTick();
    renderSlice(plane);
  } catch (e: any) {
    if (seq !== requestSeqMap[planeKey]) return;
    console.error(`加载 ${plane} 切片失败:`, e);
  }
}

// 切片索引超出范围，或偏离中点 >40% 时返回 true
function shouldAutoCenter(currentIndex: number, total: number): boolean {
  if (total <= 0) return false;
  if (currentIndex < 0 || currentIndex >= total) return true;
  const center = Math.floor(total / 2);
  return Math.abs(currentIndex - center) > Math.floor(total * 0.4);
}

// 滑块拖动时直接更新索引并加载（无 debounce，让用户立即看到反馈）
function onSliceChange(plane: string, index: number) {
  if (plane === "axial") sliceAxial.value = index;
  else if (plane === "sagittal") sliceSagittal.value = index;
  else sliceCoronal.value = index;
  // 滑块拖动用 debounce 100ms，避免拖动过程中过多请求
  if (wheelDebounce) clearTimeout(wheelDebounce);
  wheelDebounce = setTimeout(() => {
    loadSlice(plane, index);
  }, 80);
}

function renderSlice(plane: string) {
  const canvasMap: Record<string, HTMLCanvasElement | null> = {
    axial: canvasAxial.value,
    sagittal: canvasSagittal.value,
    coronal: canvasCoronal.value,
  };
  const dataMap: Record<
    string,
    {
      prediction: number[][];
      ground_truth: number[][];
      mri?: number[][];
    } | null
  > = {
    axial: sliceDataAxial.value,
    sagittal: sliceDataSagittal.value,
    coronal: sliceDataCoronal.value,
  };

  const canvas = canvasMap[plane];
  const data = dataMap[plane];
  if (!canvas || !data) return;

  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const { prediction, ground_truth, mri } = data;
  const hasGT = ground_truth.length > 0 && ground_truth[0]?.length > 0;
  const hasMRI = !!(mri && mri.length > 0 && mri[0]?.length > 0);
  const height = hasMRI
    ? mri!.length
    : hasGT
      ? ground_truth.length
      : prediction.length;
  const width = hasMRI
    ? (mri![0]?.length ?? 0)
    : hasGT
      ? (ground_truth[0]?.length ?? 0)
      : (prediction[0]?.length ?? 0);
  if (width === 0 || height === 0) return;

  canvas.width = width;
  canvas.height = height;

  const imageData = ctx.createImageData(width, height);
  const pixels = imageData.data;

  const colorTable: number[][] = [];
  for (let i = 0; i <= 3; i++) {
    colorTable[i] = [...labelColor(i)];
  }

  const alpha = overlayOpacity.value;

  for (let y = 0; y < height; y++) {
    const rowOffset = y * width * 4;
    for (let x = 0; x < width; x++) {
      const idx = rowOffset + x * 4;
      if (hasMRI) {
        const mriValue = mri![y][x] ?? 0;
        pixels[idx] = mriValue;
        pixels[idx + 1] = mriValue;
        pixels[idx + 2] = mriValue;
        pixels[idx + 3] = 255;

        if (hasGT) {
          const gt = ground_truth[y][x] ?? 0;
          if (gt !== 0) {
            const gtColor = colorTable[gt] || colorTable[0];
            pixels[idx] = (pixels[idx] * (1 - alpha) + gtColor[0] * alpha) | 0;
            pixels[idx + 1] =
              (pixels[idx + 1] * (1 - alpha) + gtColor[1] * alpha) | 0;
            pixels[idx + 2] =
              (pixels[idx + 2] * (1 - alpha) + gtColor[2] * alpha) | 0;
          }
        }

        const pred = prediction[y]?.[x] ?? 0;
        if (pred !== 0) {
          const predColor = colorTable[pred] || colorTable[0];
          pixels[idx] = (pixels[idx] * (1 - alpha) + predColor[0] * alpha) | 0;
          pixels[idx + 1] =
            (pixels[idx + 1] * (1 - alpha) + predColor[1] * alpha) | 0;
          pixels[idx + 2] =
            (pixels[idx + 2] * (1 - alpha) + predColor[2] * alpha) | 0;
        }
      } else if (hasGT) {
        const gt = ground_truth[y][x] ?? 0;
        const pred = prediction[y]?.[x] ?? 0;
        const gtColor = colorTable[gt] || colorTable[0];
        pixels[idx] = gtColor[0];
        pixels[idx + 1] = gtColor[1];
        pixels[idx + 2] = gtColor[2];
        pixels[idx + 3] = 255;
        if (pred !== 0) {
          const predColor = colorTable[pred] || colorTable[0];
          pixels[idx] = (pixels[idx] * (1 - alpha) + predColor[0] * alpha) | 0;
          pixels[idx + 1] =
            (pixels[idx + 1] * (1 - alpha) + predColor[1] * alpha) | 0;
          pixels[idx + 2] =
            (pixels[idx + 2] * (1 - alpha) + predColor[2] * alpha) | 0;
        }
      } else {
        const pred = prediction[y]?.[x] ?? 0;
        const predColor = colorTable[pred] || colorTable[0];
        pixels[idx] = predColor[0];
        pixels[idx + 1] = predColor[1];
        pixels[idx + 2] = predColor[2];
        pixels[idx + 3] = 255;
      }
    }
  }
  ctx.putImageData(imageData, 0, 0);
}

// ===== 滚轮切换切片 =====
let wheelDebounce: ReturnType<typeof setTimeout> | null = null;
function onWheel(plane: string, e: WheelEvent) {
  const totalMap: Record<string, { ref: typeof sliceAxial; total: number }> = {
    axial: { ref: sliceAxial, total: totalSlicesAxial.value },
    sagittal: { ref: sliceSagittal, total: totalSlicesSagittal.value },
    coronal: { ref: sliceCoronal, total: totalSlicesCoronal.value },
  };
  const item = totalMap[plane];
  if (!item || item.total <= 1) return;

  const delta = e.deltaY > 0 ? 1 : -1;
  const next = Math.max(0, Math.min(item.total - 1, item.ref.value + delta));
  if (next !== item.ref.value) {
    item.ref.value = next;
    if (wheelDebounce) clearTimeout(wheelDebounce);
    wheelDebounce = setTimeout(() => {
      loadSlice(plane, next);
    }, 100);
  }
}

watch(selectedModality, () => loadAllSlices());

watch(overlayOpacity, () => {
  requestAnimationFrame(() => {
    renderSlice("axial");
    renderSlice("sagittal");
    renderSlice("coronal");
  });
});

function resetState() {
  stopPolling();
  predictionId.value = "";
  status.value = "";
  progress.value = 0;
  statusMessage.value = "";
  predictionStats.value = null;
  elapsedTime.value = 0;
  sliceDataAxial.value = null;
  sliceDataSagittal.value = null;
  sliceDataCoronal.value = null;
  // 重置自动居中标记，下次加载时重新居中
  autoCentered.value = { axial: false, sagittal: false, coronal: false };
}

// ===== 下载处理 =====
function currentSliceIndex(plane: "axial" | "sagittal" | "coronal"): number {
  if (plane === "axial") return sliceAxial.value;
  if (plane === "sagittal") return sliceSagittal.value;
  return sliceCoronal.value;
}

async function onDownloadNii() {
  if (!predictionId.value || downloading.value.nii) return;
  downloading.value.nii = true;
  try {
    const blob = await downloadPredictionNii(predictionId.value);
    saveBlob(blob, `prediction_${predictionId.value}.nii.gz`);
    ElMessage.success({
      message: "NIfTI 标签图已下载",
      duration: 1500,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error(
      "下载 NIfTI 失败: " + (e?.response?.data?.detail || e.message),
    );
  } finally {
    downloading.value.nii = false;
  }
}

async function onDownloadPng() {
  if (!predictionId.value || downloading.value.png) return;
  downloading.value.png = true;
  try {
    const plane = snapshotPlane.value;
    const index = currentSliceIndex(plane);
    const blob = await downloadPredictionSnapshot(
      predictionId.value,
      plane,
      index,
      selectedModality.value,
    );
    saveBlob(blob, `prediction_${predictionId.value}_${plane}_${index}.png`);
    ElMessage.success({
      message: "PNG 快照已下载",
      duration: 1500,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error(
      "下载 PNG 失败: " + (e?.response?.data?.detail || e.message),
    );
  } finally {
    downloading.value.png = false;
  }
}

async function onDownloadCsv() {
  if (!predictionId.value || downloading.value.csv) return;
  downloading.value.csv = true;
  try {
    const blob = await downloadPredictionStats(predictionId.value);
    saveBlob(blob, `prediction_${predictionId.value}_stats.csv`);
    ElMessage.success({
      message: "CSV 统计已下载",
      duration: 1500,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error(
      "下载 CSV 失败: " + (e?.response?.data?.detail || e.message),
    );
  } finally {
    downloading.value.csv = false;
  }
}

onBeforeUnmount(() => {
  stopPolling();
});
</script>

<style scoped>
.sample-test {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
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

/* 工序指引条 */
.workflow-strip {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-3) var(--sp-4);
  background: var(--paper-soft);
  border-left: 2px solid var(--accent);
  flex-wrap: wrap;
}

.workflow-eyebrow {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--accent);
  flex-shrink: 0;
}

.workflow-list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-5);
  margin: 0;
  padding: 0;
  list-style: none;
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.workflow-list li {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.workflow-cascade {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-3);
  width: 100%;
}

.progress-with-num {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin: var(--sp-3) 0;
}

.progress-num {
  font-size: var(--fs-h3);
  font-weight: 600;
  color: var(--accent);
  letter-spacing: var(--ls-meta);
  min-width: 60px;
  text-align: right;
}

.workflow-step {
  display: inline-flex;
  align-items: baseline;
  gap: var(--sp-2);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
  padding: 4px 12px;
  border-left: 2px solid var(--accent);
  background: var(--accent-soft);
  border-radius: 0 var(--r-pill) var(--r-pill) 0;
}

.step-no {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  font-weight: 500;
}

/* 章节 */
.article-sections {
  display: flex;
  flex-direction: column;
}

.section {
  border-top: 1px solid var(--rule);
  padding: var(--sp-5) 0;
}

.section:first-child {
  border-top: none;
  padding-top: 0;
}

.section-head {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-4);
  flex-wrap: wrap;
}

.section-no {
  font-family: var(--font-mono);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--accent);
  letter-spacing: var(--ls-meta);
  flex-shrink: 0;
  padding-top: 2px;
  min-width: 32px;
}

.section-titles {
  flex: 1;
  min-width: 200px;
}

.section-title {
  font-family: var(--font-display);
  font-size: var(--fs-h1);
  font-weight: 600;
  color: var(--ink-1);
  line-height: var(--lh-tight);
  letter-spacing: var(--ls-display);
  margin-bottom: 2px;
}

.section-desc {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  line-height: var(--lh-snug);
}

.section-body {
  padding: var(--sp-4) 0 0 calc(32px + var(--sp-4));
}

/* 输入/状态双栏 */
.io-grid {
  display: grid;
  grid-template-columns: 340px 1fr;
  gap: var(--sp-5);
}

.upload-pane {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  padding: var(--sp-5);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
}

.sample-upload {
  width: 100%;
}

.sample-upload :deep(.el-upload-dragger) {
  padding: 24px 16px;
  border-radius: var(--r-soft);
  border: 1px dashed var(--rule-strong);
  background: var(--paper);
  transition:
    border-color var(--t-fast),
    background var(--t-fast);
}

.sample-upload :deep(.el-upload-dragger:hover) {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.upload-icon {
  font-size: 36px;
  color: var(--ink-5);
  margin-bottom: var(--sp-2);
}

.sample-upload :deep(.el-upload__text) {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.sample-upload :deep(.el-upload__text em) {
  color: var(--accent);
  font-style: normal;
  font-weight: 500;
}

.sample-upload :deep(.el-upload__tip) {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

.status-pane {
  padding: var(--sp-5);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200px;
}

.status-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-2);
}

.status-empty-text {
  font-family: var(--font-display);
  font-size: var(--fs-meta);
  font-style: italic;
  color: var(--ink-4);
}

.status-content {
  width: 100%;
}

.status-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-bottom: var(--sp-2);
}

.status-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  min-width: 80px;
}

.status-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-meta);
  color: var(--ink-1);
}

.status-message {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  margin: var(--sp-2) 0;
}

.status-message.status-failed {
  color: var(--signal-neg);
}

.status-hint {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-5);
  margin-top: var(--sp-1);
}

/* 失败/进行中操作按钮 */
.status-actions {
  display: flex;
  gap: var(--sp-2);
  margin-top: var(--sp-2);
}

/* 文件预览条 */
.file-preview {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3);
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  margin-top: var(--sp-2);
}

.file-preview .file-name {
  flex: 1;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-meta);
  color: var(--ink-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border: 1px solid transparent;
  border-radius: var(--r-soft);
  background: transparent;
  color: var(--ink-4);
  cursor: pointer;
  padding: 0;
  transition:
    color var(--t-fast),
    background var(--t-fast);
}

.file-clear:hover {
  color: var(--signal-neg);
  background: var(--accent-soft);
}

/* 上传中状态 */
.sample-upload.uploading {
  opacity: 0.7;
  pointer-events: none;
}

.sample-upload.uploading .upload-icon {
  color: var(--accent);
}

/* 查看器控件 */
.viewer-controls {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-left: auto;
  flex-wrap: wrap;
}

.control-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  white-space: nowrap;
}

.control-value {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--ink-2);
  min-width: 36px;
}

.control-sep {
  width: 1px;
  height: 14px;
  background: var(--rule-strong);
  margin: 0 var(--sp-1);
}

/* 切片网格 */
.viewer-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-3);
}

.viewer-cell {
  position: relative;
  background: var(--paper-soft);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 1;
}

.slice-canvas {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  image-rendering: pixelated;
}

.cell-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-display);
  font-style: italic;
  font-size: var(--fs-meta);
  color: var(--ink-4);
  background: var(--paper-soft);
}

/* 切片索引滑块行 */
.slice-slider-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-top: var(--sp-4);
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  flex-wrap: wrap;
}

.slider-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-3);
  white-space: nowrap;
  min-width: 48px;
}

.slice-slider {
  flex: 1;
  min-width: 120px;
}

.slider-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-micro);
  color: var(--ink-2);
  min-width: 56px;
  text-align: right;
}

.slider-sep {
  width: 1px;
  height: 18px;
  background: var(--rule-strong);
  margin: 0 var(--sp-1);
}

.slice-info-bar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--sp-1) var(--sp-2);
  background: rgba(26, 26, 26, 0.72);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: #ffffff;
  pointer-events: none;
}

.slice-plane-badge {
  font-weight: 500;
  letter-spacing: var(--ls-meta);
}

.slice-index-text {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

/* 行内图例 */
.region-legend {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  margin-top: var(--sp-4);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--rule);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-3);
  flex-wrap: wrap;
}

.legend-eyebrow {
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
}

.legend-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: var(--r-pill);
}

/* 真 3D 肿瘤面板 */
.t3d-block {
  margin-top: var(--sp-4);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--rule);
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}

.t3d-head {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.col-tag {
  font-family: var(--font-mono);
  font-weight: 600;
  color: var(--accent);
  letter-spacing: var(--ls-meta);
}

.t3d-head-text {
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

.t3d-canvas-wrap {
  position: relative;
  height: min(520px, calc(100vh - 320px));
  min-height: 360px;
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
}

.t3d-canvas-wrap :deep(.tumor3d-viewer) {
  aspect-ratio: auto;
  height: 100%;
}

/* 饼图 */
.stats-chart-wrapper {
  max-width: 520px;
  margin: 0 auto;
}

/* 数字统计行 */
.stats-numbers {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-4);
  margin-bottom: var(--sp-4);
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface-sunk);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
}

.stat-cell {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-width: 180px;
}

.stat-dot {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex: none;
}

.stat-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-name {
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.stat-value {
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

/* 下载卡片 */
.download-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-4);
}

.download-card {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  transition: border-color var(--t-fast);
}

.download-card:hover {
  border-color: var(--accent);
}

.card-head {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
}

.card-format {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 2px 6px;
  border-radius: var(--r-soft);
  letter-spacing: var(--ls-meta);
}

.card-title {
  font-family: var(--font-display);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-1);
}

.card-desc {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-3);
  line-height: var(--lh-snug);
  margin: 0;
  flex: 1;
}

.snapshot-controls {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-top: auto;
}

.download-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 6px 12px;
  background: var(--accent);
  color: #ffffff;
  border: 1px solid var(--accent);
  border-radius: var(--r-soft);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition:
    background var(--t-fast),
    border-color var(--t-fast),
    opacity var(--t-fast);
  margin-top: auto;
  align-self: flex-start;
}

.download-btn:hover:not(:disabled) {
  background: var(--accent-strong, var(--accent));
}

/* AI 解读按钮：软底描边变体，与主下载按钮区分 */
.download-btn.ai-btn {
  background: var(--accent-soft);
  color: var(--accent-ink);
  border-color: var(--accent);
}

.download-btn.ai-btn:hover:not(:disabled) {
  background: var(--accent);
  color: #ffffff;
}

.download-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

/* 在线推理页：切片右上角 AI 快捷解读 + 工具栏 AI 按钮 */
.slice-ai-chip {
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--accent);
  border-radius: 999px;
  background: rgba(250, 248, 244, 0.92);
  color: var(--accent-ink);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
}

.slice-ai-chip:hover {
  background: var(--accent);
  color: #ffffff;
}

.ai-inline-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 12px;
  border: 1px solid var(--accent);
  border-radius: var(--r-soft);
  background: var(--accent);
  color: #ffffff;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
}

.ai-inline-btn:hover:not(:disabled) {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
}

.ai-inline-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 响应式 */
@media (max-width: 1024px) {
  .section-body {
    padding-left: 0;
  }
  .io-grid {
    grid-template-columns: 1fr;
  }
  .viewer-grid {
    grid-template-columns: 1fr;
  }
  .viewer-controls {
    margin-left: 0;
  }
  .download-grid {
    grid-template-columns: 1fr;
  }
}
</style>
