<template>
  <div class="sample-test-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>
        <el-icon><Cpu /></el-icon>
        样例测试 - 在线推理
      </h2>
      <p class="page-desc">上传 MRI 影像文件，使用训练好的模型进行在线分割推理，并实时查看结果</p>
    </div>

    <!-- 操作指南 -->
    <el-alert
      title="操作指南"
      type="info"
      :closable="false"
      show-icon
      style="border-radius: 6px;"
    >
      ①上传MRI文件(.nii.gz/.npz)或选择演示病例 → ②等待推理完成 → ③三视图查看分割结果与原始影像叠加 → ④查看体积统计
    </el-alert>

    <!-- 上传 & 状态区域 -->
    <div class="top-panel">
      <!-- 左侧：上传区域 -->
      <div class="upload-section">
        <el-upload
          ref="uploadRef"
          class="sample-upload"
          drag
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleFileChange"
          accept=".nii.gz,.npz"
        >
          <el-icon class="upload-icon"><Upload /></el-icon>
          <div class="el-upload__text">
            将文件拖拽到此处，或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">支持 .nii.gz / .npz 格式</div>
          </template>
        </el-upload>

        <!-- 演示病例快速选择 -->
        <div class="demo-select-area">
          <span class="demo-label">或选择演示病例：</span>
          <el-select
            v-model="selectedDemoCase"
            placeholder="选择演示病例"
            size="small"
            style="width: 220px"
            :loading="demoLoading"
            clearable
            @change="handleDemoSelect"
          >
            <el-option
              v-for="c in demoCases"
              :key="c.case_id"
              :label="c.case_id"
              :value="c.case_id"
            />
          </el-select>
        </div>
      </div>

      <!-- 右侧：推理状态 -->
      <div class="status-section">
        <div v-if="!predictionId" class="status-empty">
          <el-icon :size="40" color="#c0c4cc"><PictureFilled /></el-icon>
          <span>请上传文件或选择演示病例开始推理</span>
        </div>

        <div v-else class="status-content">
          <div class="status-row">
            <span class="status-label">推理状态：</span>
            <el-tag :type="statusTagType" effect="dark" size="small">
              {{ statusText }}
            </el-tag>
          </div>

          <el-progress
            :percentage="progress"
            :status="progressStatus"
            :stroke-width="18"
            striped
            striped-flow
            style="margin: 12px 0"
          />

          <div v-if="statusMessage" class="status-message">
            {{ statusMessage }}
          </div>

          <div v-if="elapsedTime > 0" class="status-row">
            <span class="status-label">推理耗时：</span>
            <span class="status-value">{{ elapsedTime.toFixed(1) }}s</span>
          </div>

          <div v-if="predictionStats" class="status-row">
            <span class="status-label">分割统计：</span>
            <span class="status-value">
              TC {{ (predictionStats.tc_ratio * 100).toFixed(1) }}% /
              WT {{ (predictionStats.wt_ratio * 100).toFixed(1) }}% /
              ET {{ (predictionStats.et_ratio * 100).toFixed(1) }}%
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- 可视化结果区域 -->
    <div v-if="isCompleted" class="viewer-section">
      <div class="viewer-toolbar">
        <span class="viewer-title">三视图切片查看</span>
        <div class="viewer-controls">
          <el-slider
            v-model="overlayOpacity"
            :min="0"
            :max="1"
            :step="0.05"
            :show-tooltip="false"
            style="width: 120px"
          />
          <span class="control-label">叠加透明度: {{ (overlayOpacity * 100).toFixed(0) }}%</span>
          <el-divider direction="vertical" />
          <span class="control-label">MRI模态</span>
          <el-select v-model="selectedModality" size="small" style="width: 140px">
            <el-option label="T1原生" value="t1n" />
            <el-option label="T1对比增强" value="t1c" />
            <el-option label="T2 FLAIR" value="t2f" />
            <el-option label="T2加权" value="t2w" />
          </el-select>
        </div>
      </div>

      <div class="viewer-grid">
        <!-- Axial -->
        <div class="viewer-cell" @wheel.prevent="onWheel('axial', $event)">
          <canvas ref="canvasAxial" class="slice-canvas" />
          <div class="slice-info-bar">
            <span class="slice-plane-badge">横断面 Axial</span>
            <span class="slice-index-text">{{ sliceAxial + 1 }} / {{ totalSlicesAxial }}</span>
          </div>
        </div>
        <!-- Sagittal -->
        <div class="viewer-cell" @wheel.prevent="onWheel('sagittal', $event)">
          <canvas ref="canvasSagittal" class="slice-canvas" />
          <div class="slice-info-bar">
            <span class="slice-plane-badge">矢状面 Sagittal</span>
            <span class="slice-index-text">{{ sliceSagittal + 1 }} / {{ totalSlicesSagittal }}</span>
          </div>
        </div>
        <!-- Coronal -->
        <div class="viewer-cell" @wheel.prevent="onWheel('coronal', $event)">
          <canvas ref="canvasCoronal" class="slice-canvas" />
          <div class="slice-info-bar">
            <span class="slice-plane-badge">冠状面 Coronal</span>
            <span class="slice-index-text">{{ sliceCoronal + 1 }} / {{ totalSlicesCoronal }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 分割统计饼图 -->
    <div v-if="isCompleted && predictionStats" class="stats-section">
      <h3 class="stats-title">分割区域体积占比</h3>
      <div class="stats-chart-wrapper">
        <v-chart :option="pieOption" style="height: 280px; width: 100%;" autoresize />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
import { Upload, Cpu, PictureFilled } from '@element-plus/icons-vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import {
  uploadSampleFile,
  getPredictionStatus,
  getPredictionSlice,
  getDemoCases,
} from '../api/predict'
import type { PredictionStatusResponse } from '../types'

use([PieChart, TitleComponent, TooltipComponent, LegendComponent, CanvasRenderer])

// ===== 状态变量 =====
const predictionId = ref('')
const status = ref('')
const progress = ref(0)
const statusMessage = ref('')
const predictionStats = ref<PredictionStatusResponse['stats'] | null>(null)
const elapsedTime = ref(0)
const demoCases = ref<any[]>([])
const demoLoading = ref(false)
const selectedDemoCase = ref('')

let pollTimer: ReturnType<typeof setInterval> | null = null
let startTime = 0

// ===== 切片查看 =====
const canvasAxial = ref<HTMLCanvasElement | null>(null)
const canvasSagittal = ref<HTMLCanvasElement | null>(null)
const canvasCoronal = ref<HTMLCanvasElement | null>(null)
const sliceAxial = ref(64)
const sliceSagittal = ref(64)
const sliceCoronal = ref(64)
const totalSlicesAxial = ref(1)
const totalSlicesSagittal = ref(1)
const totalSlicesCoronal = ref(1)
const overlayOpacity = ref(0.5)
const selectedModality = ref('t1c')

const sliceDataAxial = ref<{ prediction: number[][]; ground_truth: number[][]; mri?: number[][] } | null>(null)
const sliceDataSagittal = ref<{ prediction: number[][]; ground_truth: number[][]; mri?: number[][] } | null>(null)
const sliceDataCoronal = ref<{ prediction: number[][]; ground_truth: number[][]; mri?: number[][] } | null>(null)

// ===== 颜色映射 =====
const labelColors: Record<number, [number, number, number]> = {
  0: [255, 255, 255],
  1: [231, 76, 60],
  2: [46, 204, 113],
  3: [52, 152, 219],
}

function labelColor(label: number): [number, number, number] {
  return labelColors[label] ?? [255, 255, 255]
}

// ===== 计算属性 =====
const isCompleted = computed(() => status.value === 'completed')
const isFailed = computed(() => status.value === 'failed')

const statusTagType = computed(() => {
  if (status.value === 'completed') return 'success'
  if (status.value === 'failed') return 'danger'
  if (status.value === 'processing') return 'warning'
  return 'info'
})

const statusText = computed(() => {
  const map: Record<string, string> = {
    pending: '排队中',
    processing: '推理中',
    completed: '已完成',
    failed: '失败',
  }
  return map[status.value] ?? status.value
})

const progressStatus = computed(() => {
  if (isCompleted.value) return 'success' as const
  if (isFailed.value) return 'exception' as const
  return undefined
})

// ===== 饼图配置 =====
const pieOption = computed(() => {
  if (!predictionStats.value) return {}
  const s = predictionStats.value
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
    legend: { bottom: 10, left: 'center' },
    series: [
      {
        type: 'pie',
        radius: ['35%', '65%'],
        avoidLabelOverlap: true,
        itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        label: { show: true, formatter: '{b}\n{d}%' },
        data: [
          { value: s.tc_ratio, name: 'TC (坏死核心)', itemStyle: { color: '#E74C3C' } },
          { value: s.wt_ratio - s.tc_ratio - s.et_ratio, name: 'Edema (水肿)', itemStyle: { color: '#2ECC71' } },
          { value: s.et_ratio, name: 'ET (增强肿瘤)', itemStyle: { color: '#3498DB' } },
        ].filter(d => d.value > 0),
      },
    ],
  }
})

// ===== 文件上传处理 =====
async function handleFileChange(uploadFile: any) {
  const file = uploadFile.raw as File
  if (!file) return

  resetState()
  try {
    const res = await uploadSampleFile(file)
    predictionId.value = res.prediction_id
    startTime = Date.now()
    startPolling()
  } catch (e: any) {
    statusMessage.value = '上传失败: ' + (e?.response?.data?.detail || e.message)
    status.value = 'failed'
  }
}

// ===== 演示病例选择 =====
async function handleDemoSelect(caseId: string) {
  if (!caseId) return
  resetState()
  // 演示病例直接以 case_id 作为 prediction_id 请求
  predictionId.value = caseId
  status.value = 'processing'
  progress.value = 50
  statusMessage.value = '加载演示病例...'
  startTime = Date.now()
  // 尝试直接加载切片
  try {
    await loadAllSlices()
    status.value = 'completed'
    progress.value = 100
    statusMessage.value = '演示病例加载完成'
    // 尝试获取状态
    try {
      const st = await getPredictionStatus(caseId)
      if (st.stats) predictionStats.value = st.stats
    } catch {
      // 演示病例可能没有状态接口，忽略
    }
  } catch {
    // 如果直接加载失败，走上传流程
    statusMessage.value = '演示病例加载失败，请尝试上传文件'
    status.value = 'failed'
  }
}

// ===== 轮询逻辑 =====
function startPolling() {
  stopPolling()
  pollTimer = setInterval(async () => {
    elapsedTime.value = (Date.now() - startTime) / 1000
    try {
      const res = await getPredictionStatus(predictionId.value)
      status.value = res.status
      progress.value = Math.round(res.progress * 100)
      statusMessage.value = res.message || ''
      if (res.stats) predictionStats.value = res.stats

      if (res.status === 'completed') {
        stopPolling()
        progress.value = 100
        await loadAllSlices()
      } else if (res.status === 'failed') {
        stopPolling()
      }
    } catch (e: any) {
      stopPolling()
      status.value = 'failed'
      statusMessage.value = '查询状态失败: ' + (e?.response?.data?.detail || e.message)
    }
  }, 2000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

// ===== 切片加载与渲染 =====
async function loadAllSlices() {
  await Promise.all([
    loadSlice('axial', sliceAxial.value),
    loadSlice('sagittal', sliceSagittal.value),
    loadSlice('coronal', sliceCoronal.value),
  ])
}

async function loadSlice(plane: string, index: number) {
  try {
    const data = await getPredictionSlice(predictionId.value, plane, index, selectedModality.value)
    if (plane === 'axial') {
      sliceDataAxial.value = data
      totalSlicesAxial.value = data.total_slices
    } else if (plane === 'sagittal') {
      sliceDataSagittal.value = data
      totalSlicesSagittal.value = data.total_slices
    } else {
      sliceDataCoronal.value = data
      totalSlicesCoronal.value = data.total_slices
    }
    await nextTick()
    renderSlice(plane)
  } catch (e: any) {
    console.error(`加载 ${plane} 切片失败:`, e)
  }
}

function renderSlice(plane: string) {
  const canvasMap: Record<string, HTMLCanvasElement | null> = {
    axial: canvasAxial.value,
    sagittal: canvasSagittal.value,
    coronal: canvasCoronal.value,
  }
  const dataMap: Record<string, { prediction: number[][]; ground_truth: number[][]; mri?: number[][] } | null> = {
    axial: sliceDataAxial.value,
    sagittal: sliceDataSagittal.value,
    coronal: sliceDataCoronal.value,
  }

  const canvas = canvasMap[plane]
  const data = dataMap[plane]
  if (!canvas || !data) return

  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const { prediction, ground_truth, mri } = data
  const hasGT = ground_truth.length > 0 && ground_truth[0]?.length > 0
  const hasMRI = !!(mri && mri.length > 0 && mri[0]?.length > 0)
  const height = hasMRI ? mri!.length : (hasGT ? ground_truth.length : prediction.length)
  const width = hasMRI ? (mri![0]?.length ?? 0) : (hasGT ? (ground_truth[0]?.length ?? 0) : (prediction[0]?.length ?? 0))
  if (width === 0 || height === 0) return

  canvas.width = width
  canvas.height = height

  const imageData = ctx.createImageData(width, height)
  const pixels = imageData.data

  // 预计算颜色查找表
  const colorTable: number[][] = []
  for (let i = 0; i <= 3; i++) {
    colorTable[i] = [...labelColor(i)]
  }

  const alpha = overlayOpacity.value

  for (let y = 0; y < height; y++) {
    const rowOffset = y * width * 4
    for (let x = 0; x < width; x++) {
      const idx = rowOffset + x * 4
      if (hasMRI) {
        // MRI 灰度背景
        const mriValue = mri![y][x] ?? 0
        pixels[idx] = mriValue
        pixels[idx + 1] = mriValue
        pixels[idx + 2] = mriValue
        pixels[idx + 3] = 255

        // 半透明叠加 ground_truth（label 1-3）
        if (hasGT) {
          const gt = ground_truth[y][x] ?? 0
          if (gt !== 0) {
            const gtColor = colorTable[gt] || colorTable[0]
            pixels[idx] = (pixels[idx] * (1 - alpha) + gtColor[0] * alpha) | 0
            pixels[idx + 1] = (pixels[idx + 1] * (1 - alpha) + gtColor[1] * alpha) | 0
            pixels[idx + 2] = (pixels[idx + 2] * (1 - alpha) + gtColor[2] * alpha) | 0
          }
        }

        // 半透明叠加 prediction（label 1-3）
        const pred = prediction[y]?.[x] ?? 0
        if (pred !== 0) {
          const predColor = colorTable[pred] || colorTable[0]
          pixels[idx] = (pixels[idx] * (1 - alpha) + predColor[0] * alpha) | 0
          pixels[idx + 1] = (pixels[idx + 1] * (1 - alpha) + predColor[1] * alpha) | 0
          pixels[idx + 2] = (pixels[idx + 2] * (1 - alpha) + predColor[2] * alpha) | 0
        }
      } else if (hasGT) {
        // 无 MRI：原始逻辑
        const gt = ground_truth[y][x] ?? 0
        const pred = prediction[y]?.[x] ?? 0
        const gtColor = colorTable[gt] || colorTable[0]
        pixels[idx] = gtColor[0]
        pixels[idx + 1] = gtColor[1]
        pixels[idx + 2] = gtColor[2]
        pixels[idx + 3] = 255
        if (pred !== 0) {
          const predColor = colorTable[pred] || colorTable[0]
          pixels[idx] = (pixels[idx] * (1 - alpha) + predColor[0] * alpha) | 0
          pixels[idx + 1] = (pixels[idx + 1] * (1 - alpha) + predColor[1] * alpha) | 0
          pixels[idx + 2] = (pixels[idx + 2] * (1 - alpha) + predColor[2] * alpha) | 0
        }
      } else {
        // 无 MRI 无 GT：仅预测
        const pred = prediction[y]?.[x] ?? 0
        const predColor = colorTable[pred] || colorTable[0]
        pixels[idx] = predColor[0]
        pixels[idx + 1] = predColor[1]
        pixels[idx + 2] = predColor[2]
        pixels[idx + 3] = 255
      }
    }
  }
  ctx.putImageData(imageData, 0, 0)
}

// ===== 滚轮切换切片 =====
let wheelDebounce: ReturnType<typeof setTimeout> | null = null
function onWheel(plane: string, e: WheelEvent) {
  const totalMap: Record<string, { ref: typeof sliceAxial; total: number }> = {
    axial: { ref: sliceAxial, total: totalSlicesAxial.value },
    sagittal: { ref: sliceSagittal, total: totalSlicesSagittal.value },
    coronal: { ref: sliceCoronal, total: totalSlicesCoronal.value },
  }
  const item = totalMap[plane]
  if (!item || item.total <= 1) return

  const delta = e.deltaY > 0 ? 1 : -1
  const next = Math.max(0, Math.min(item.total - 1, item.ref.value + delta))
  if (next !== item.ref.value) {
    item.ref.value = next
    if (wheelDebounce) clearTimeout(wheelDebounce)
    wheelDebounce = setTimeout(() => {
      loadSlice(plane, next)
    }, 100)
  }
}

// ===== MRI模态变化时重新加载 =====
watch(selectedModality, () => loadAllSlices())

// ===== 叠加透明度变化时重绘 =====
watch(overlayOpacity, () => {
  requestAnimationFrame(() => {
    renderSlice('axial')
    renderSlice('sagittal')
    renderSlice('coronal')
  })
})

// ===== 重置状态 =====
function resetState() {
  stopPolling()
  predictionId.value = ''
  status.value = ''
  progress.value = 0
  statusMessage.value = ''
  predictionStats.value = null
  elapsedTime.value = 0
  selectedDemoCase.value = ''
  sliceDataAxial.value = null
  sliceDataSagittal.value = null
  sliceDataCoronal.value = null
}

// ===== 初始化加载演示病例列表 =====
async function loadDemoCases() {
  demoLoading.value = true
  try {
    const res = await getDemoCases()
    demoCases.value = res.cases || []
  } catch {
    demoCases.value = []
  } finally {
    demoLoading.value = false
  }
}

// ===== 生命周期 =====
loadDemoCases()

onBeforeUnmount(() => {
  stopPolling()
})
</script>

<style scoped>
.sample-test-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px 20px;
}

.page-header h2 {
  margin: 0 0 4px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.page-desc {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

/* 顶部面板 */
.top-panel {
  display: flex;
  gap: 16px;
}

.upload-section {
  flex: 0 0 340px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

.sample-upload {
  width: 100%;
}

.sample-upload :deep(.el-upload-dragger) {
  padding: 30px 20px;
  border-radius: 8px;
}

.upload-icon {
  font-size: 48px;
  color: #c0c4cc;
  margin-bottom: 8px;
}

.demo-select-area {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

.demo-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

/* 状态区域 */
.status-section {
  flex: 1;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.status-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  color: #909399;
  font-size: 14px;
}

.status-content {
  width: 100%;
}

.status-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.status-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.status-value {
  font-size: 13px;
  color: #303133;
  font-weight: 500;
}

.status-message {
  font-size: 12px;
  color: #909399;
  margin: 4px 0;
}

/* 可视化区域 */
.viewer-section {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px;
}

.viewer-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.viewer-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.viewer-controls {
  display: flex;
  align-items: center;
  gap: 10px;
}

.control-label {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}

.viewer-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.viewer-cell {
  position: relative;
  background: #fafafa;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 1;
}

.slice-canvas {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  image-rendering: pixelated;
}

.slice-info-bar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 8px;
  background: rgba(0, 0, 0, 0.55);
  font-size: 12px;
  color: #fff;
  pointer-events: none;
}

.slice-plane-badge {
  font-weight: 600;
}

.slice-index-text {
  font-family: monospace;
}

/* 统计区域 */
.stats-section {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px 20px;
}

.stats-title {
  margin: 0 0 12px 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.stats-chart-wrapper {
  max-width: 500px;
  margin: 0 auto;
}

/* 响应式 */
@media (max-width: 900px) {
  .top-panel {
    flex-direction: column;
  }
  .upload-section {
    flex: none;
  }
  .viewer-grid {
    grid-template-columns: 1fr;
  }
}
</style>
