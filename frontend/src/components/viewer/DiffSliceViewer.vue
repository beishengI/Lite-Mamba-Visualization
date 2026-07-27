<template>
  <div
    class="slice-viewer diff-viewer"
    :class="{ focused: isFocused }"
    @wheel.prevent="onWheel"
    @mouseenter="isFocused = true"
    @mouseleave="isFocused = false"
    tabindex="0"
  >
    <canvas v-show="leftSlice && rightSlice && !error" ref="canvasRef" class="slice-canvas" />

    <!-- 初次加载浮层 -->
    <div v-if="loading && !leftSlice" class="slice-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载差异图...</span>
    </div>

    <!-- 错误浮层 -->
    <div v-else-if="error" class="slice-overlay slice-error">
      <el-icon><WarningFilled /></el-icon>
      <span>{{ error }}</span>
    </div>

    <!-- 切片信息条 -->
    <div v-if="leftSlice && rightSlice && !error" class="slice-info-bar">
      <span class="slice-plane-badge">{{ planeLabel }} · 差异</span>
      <span class="slice-index-text mono">{{ sliceIndex + 1 }} / {{ totalSlices }}</span>
    </div>

    <!-- 右上角加载角标 -->
    <div v-if="loading && leftSlice && !error" class="loading-corner">
      <el-icon class="is-loading"><Loading /></el-icon>
    </div>

    <!-- 差异图例（左上角） -->
    <div v-if="leftSlice && rightSlice && !error" class="diff-legend">
      <span class="legend-item">
        <span class="legend-dot" style="background:#2F7A3E"></span>一致
      </span>
      <span class="legend-item">
        <span class="legend-dot" style="background:#B0341E"></span>左有右无
      </span>
      <span class="legend-item">
        <span class="legend-dot" style="background:#2856A0"></span>右有左无
      </span>
      <span class="legend-item">
        <span class="legend-dot" style="background:#A66B0E"></span>标签不同
      </span>
    </div>

    <!-- 一致性统计（右下角） -->
    <div v-if="leftSlice && rightSlice && !error && diffStats" class="diff-stats">
      <span class="diff-stat-row">
        <span class="diff-stat-label">Dice（粗略）</span>
        <span class="diff-stat-value mono">{{ diffStats.dice.toFixed(3) }}</span>
      </span>
      <span class="diff-stat-row">
        <span class="diff-stat-label">不一致像素</span>
        <span class="diff-stat-value mono">{{ diffStats.disagree.toLocaleString() }}</span>
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { Loading, WarningFilled } from '@element-plus/icons-vue'
import { fetchSlice } from '../../api/cases'
import type { SliceData } from '../../types'

const props = defineProps<{
  caseId: string
  leftExpId: string
  rightExpId: string
  plane: 'axial' | 'sagittal' | 'coronal'
  sliceIndex: number
  modality: string
}>()

const emit = defineEmits<{
  (e: 'update:sliceIndex', val: number): void
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const leftSlice = ref<SliceData | null>(null)
const rightSlice = ref<SliceData | null>(null)
const loading = ref(false)
const error = ref('')
const totalSlices = ref(0)
const isFocused = ref(false)
const diffStats = ref<{ dice: number; disagree: number } | null>(null)

let debounceTimer: ReturnType<typeof setTimeout> | null = null
let requestSeq = 0

const planeLabel = computed(() => {
  const map: Record<string, string> = { axial: '横断面', sagittal: '矢状面', coronal: '冠状面' }
  return map[props.plane] ?? props.plane
})

function loadSlices(debounce = true) {
  if (!props.caseId || !props.leftExpId || !props.rightExpId) return
  if (props.leftExpId === props.rightExpId) {
    error.value = '左右实验相同，无差异'
    leftSlice.value = null
    rightSlice.value = null
    return
  }
  if (debounceTimer) clearTimeout(debounceTimer)
  const doLoad = async () => {
    const isFirstLoad = !leftSlice.value
    if (isFirstLoad) loading.value = true
    error.value = ''
    const seq = ++requestSeq
    try {
      const [left, right] = await Promise.all([
        fetchSlice(props.caseId, props.leftExpId, props.plane, props.sliceIndex, props.modality),
        fetchSlice(props.caseId, props.rightExpId, props.plane, props.sliceIndex, props.modality),
      ])
      if (seq !== requestSeq) return
      leftSlice.value = left
      rightSlice.value = right
      totalSlices.value = Math.max(left.total_slices, right.total_slices)
      await nextTick()
      renderDiff()
    } catch (e: any) {
      if (seq !== requestSeq) return
      error.value = e?.message || '加载差异图失败'
      leftSlice.value = null
      rightSlice.value = null
    } finally {
      if (seq === requestSeq) loading.value = false
    }
  }
  if (debounce) {
    debounceTimer = setTimeout(doLoad, 80)
  } else {
    doLoad()
  }
}

function renderDiff() {
  const canvas = canvasRef.value
  if (!canvas || !leftSlice.value || !rightSlice.value) return

  requestAnimationFrame(() => {
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const leftPred = leftSlice.value!.prediction
    const rightPred = rightSlice.value!.prediction
    const mri = leftSlice.value!.mri || rightSlice.value!.mri

    const height = (mri && mri.length > 0) ? mri.length : Math.max(leftPred.length, rightPred.length)
    const width = (mri && mri[0]?.length) ? mri[0].length : Math.max(leftPred[0]?.length ?? 0, rightPred[0]?.length ?? 0)
    if (!width || !height) return

    canvas.width = width
    canvas.height = height
    const imageData = ctx.createImageData(width, height)
    const pixels = imageData.data

    // 颜色（用设计令牌中的肿瘤区域色）
    // 一致：绿 #2F7A3E
    // 左有右无：红 #B0341E
    // 右有左无：蓝 #2856A0
    // 标签不同：橙 #A66B0E

    // 像素分类计数（用于粗略 Dice）
    let leftOnly = 0      // 左有右无
    let rightOnly = 0     // 右有左无
    let agreeSame = 0     // 双方一致（同非零标签）
    let differBoth = 0    // 双方都有但标签不同

    for (let y = 0; y < height; y++) {
      const rowOffset = y * width * 4
      for (let x = 0; x < width; x++) {
        const idx = rowOffset + x * 4
        const l = leftPred[y]?.[x] ?? 0
        const r = rightPred[y]?.[x] ?? 0

        // 背景灰度（MRI）
        let bg = 0
        if (mri && mri[y]) {
          bg = mri[y][x] ?? 0
        }

        if (l === 0 && r === 0) {
          // 双方都为空：仅 MRI 背景
          pixels[idx] = bg
          pixels[idx + 1] = bg
          pixels[idx + 2] = bg
          pixels[idx + 3] = 255
        } else if (l === r) {
          // 一致（同非零标签）：绿色叠加
          agreeSame++
          pixels[idx] = (bg * 0.4 + 47 * 0.6) | 0
          pixels[idx + 1] = (bg * 0.4 + 122 * 0.6) | 0
          pixels[idx + 2] = (bg * 0.4 + 62 * 0.6) | 0
          pixels[idx + 3] = 255
        } else if (l > 0 && r === 0) {
          // 左有右无：红色
          leftOnly++
          pixels[idx] = (bg * 0.4 + 176 * 0.6) | 0
          pixels[idx + 1] = (bg * 0.4 + 52 * 0.6) | 0
          pixels[idx + 2] = (bg * 0.4 + 30 * 0.6) | 0
          pixels[idx + 3] = 255
        } else if (l === 0 && r > 0) {
          // 右有左无：蓝色
          rightOnly++
          pixels[idx] = (bg * 0.4 + 40 * 0.6) | 0
          pixels[idx + 1] = (bg * 0.4 + 86 * 0.6) | 0
          pixels[idx + 2] = (bg * 0.4 + 160 * 0.6) | 0
          pixels[idx + 3] = 255
        } else {
          // 都有但标签不同：橙色
          differBoth++
          pixels[idx] = (bg * 0.4 + 166 * 0.6) | 0
          pixels[idx + 1] = (bg * 0.4 + 107 * 0.6) | 0
          pixels[idx + 2] = (bg * 0.4 + 14 * 0.6) | 0
          pixels[idx + 3] = 255
        }
      }
    }
    ctx.putImageData(imageData, 0, 0)

    // 粗略 Dice（按二值前景掩膜）：2 * |A ∩ B| / (|A| + |B|)
    // |A ∩ B| = 双方都非零的像素数 = agreeSame + differBoth
    // |A| = 左侧非零 = agreeSame + differBoth + leftOnly
    // |B| = 右侧非零 = agreeSame + differBoth + rightOnly
    const intersection = agreeSame + differBoth
    const leftSize = agreeSame + differBoth + leftOnly
    const rightSize = agreeSame + differBoth + rightOnly
    const dice = (leftSize + rightSize) > 0
      ? (2 * intersection) / (leftSize + rightSize)
      : 1
    diffStats.value = {
      dice: Math.min(1, dice),
      disagree: leftOnly + rightOnly + differBoth,
    }
  })
}

let lastWheelTime = 0
function onWheel(e: WheelEvent) {
  if (totalSlices.value <= 1) return
  const now = Date.now()
  if (now - lastWheelTime < 60) return
  lastWheelTime = now
  const delta = e.deltaY > 0 ? 1 : -1
  const next = Math.max(0, Math.min(totalSlices.value - 1, props.sliceIndex + delta))
  if (next !== props.sliceIndex) {
    emit('update:sliceIndex', next)
  }
}

watch(() => [props.caseId, props.leftExpId, props.rightExpId], () => {
  leftSlice.value = null
  rightSlice.value = null
  loadSlices(false)
})
watch(() => props.plane, () => {
  leftSlice.value = null
  rightSlice.value = null
  loadSlices(false)
})
watch(() => props.modality, () => loadSlices(false))
watch(() => props.sliceIndex, () => loadSlices(true))

onMounted(() => loadSlices(false))
onBeforeUnmount(() => {
  if (debounceTimer) clearTimeout(debounceTimer)
})
</script>

<style scoped>
/* 复用 SliceViewer 的视觉风格 */
.slice-viewer {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--paper-soft);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
  min-height: 240px;
  width: 100%;
  aspect-ratio: 1;
  outline: none;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.slice-viewer.focused {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px var(--accent);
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

.slice-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  color: var(--ink-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  background: var(--paper-soft);
}

.slice-error {
  color: var(--region-ncr);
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
  color: #FFFFFF;
  pointer-events: none;
  z-index: 2;
}

.slice-plane-badge {
  font-weight: 500;
  letter-spacing: var(--ls-meta);
}

.slice-index-text {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

.loading-corner {
  position: absolute;
  top: var(--sp-2);
  right: var(--sp-2);
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  background: rgba(26, 26, 26, 0.6);
  border-radius: var(--r-pill);
  color: #FFFFFF;
  font-size: 12px;
  z-index: 3;
}

/* 差异图例 */
.diff-legend {
  position: absolute;
  top: var(--sp-2);
  left: var(--sp-2);
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: var(--sp-1) var(--sp-2);
  background: rgba(26, 26, 26, 0.72);
  border-radius: var(--r-soft);
  font-family: var(--font-body);
  font-size: 10px;
  color: #FFFFFF;
  pointer-events: none;
  z-index: 2;
  max-width: 50%;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  white-space: nowrap;
}

.legend-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 1px;
  flex-shrink: 0;
}

/* 一致性统计 */
.diff-stats {
  position: absolute;
  top: var(--sp-2);
  right: var(--sp-2);
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  padding: var(--sp-1) var(--sp-2);
  background: rgba(26, 26, 26, 0.72);
  border-radius: var(--r-soft);
  font-family: var(--font-body);
  font-size: 10px;
  color: #FFFFFF;
  pointer-events: none;
  z-index: 2;
}

.diff-stat-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.diff-stat-label {
  color: rgba(255, 255, 255, 0.7);
}

.diff-stat-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  color: #FFFFFF;
}
</style>
