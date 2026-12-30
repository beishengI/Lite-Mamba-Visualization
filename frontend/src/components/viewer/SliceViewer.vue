<template>
  <div
    class="slice-viewer"
    :class="{ focused: isFocused }"
    @wheel.prevent="onWheel"
    @mouseenter="onActivate"
    @mousedown="onActivate"
    @mouseleave="isFocused = false"
    tabindex="0"
    @keydown="onKeydown"
  >
    <!-- Canvas 始终挂载，避免滚动加载时被卸载重建导致白屏 -->
    <canvas v-show="sliceData && !error" ref="canvasRef" class="slice-canvas" />

    <!-- 初次加载/无数据浮层：只要没有切片数据且无错误就显示占位，
         避免防抖等待期间画布区域一片空白 -->
    <div v-if="!sliceData && !error" class="slice-overlay">
      <el-icon v-if="loading" class="is-loading"><Loading /></el-icon>
      <span>{{ loading ? '加载中...' : '等待切片数据...' }}</span>
    </div>

    <!-- 错误浮层 -->
    <div v-else-if="error" class="slice-overlay slice-error">
      <el-icon><WarningFilled /></el-icon>
      <span>{{ error }}</span>
    </div>

    <!-- 切片信息条 -->
    <div v-if="sliceData && !error" class="slice-info-bar">
      <span class="slice-plane-badge">{{ planeLabel }}</span>
      <span class="slice-index-text mono">{{ sliceIndex + 1 }} / {{ totalSlices }}</span>
    </div>

    <!-- 滚动加载指示器（不阻塞显示，仅在右上角小角标） -->
    <div v-if="loading && sliceData && !error" class="loading-corner">
      <el-icon class="is-loading"><Loading /></el-icon>
    </div>

    <!-- 切片索引滑块（底部叠加，悬停时显示，可拖动） -->
    <div
      v-if="sliceData && !error && totalSlices > 1"
      class="slice-slider-bar"
      :class="{ visible: isFocused || isDragging }"
    >
      <el-slider
        :modelValue="sliceIndex"
        @update:modelValue="onSliderChange"
        @mousedown="isDragging = true"
        @mouseup="isDragging = false"
        :min="0"
        :max="Math.max(0, totalSlices - 1)"
        :show-tooltip="false"
        size="small"
      />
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
  expId: string
  plane: 'axial' | 'sagittal' | 'coronal'
  sliceIndex: number
  opacity: number
  showPrediction: boolean
  modality: string
}>()

const emit = defineEmits<{
  (e: 'update:sliceIndex', val: number): void
  /** 该切面被激活（悬停/点击/滚轮/键盘），供父组件做"当前切面"语义 */
  (e: 'activate', plane: 'axial' | 'sagittal' | 'coronal'): void
}>()

function onActivate() {
  isFocused.value = true
  emit('activate', props.plane)
}

const canvasRef = ref<HTMLCanvasElement | null>(null)
const sliceData = ref<SliceData | null>(null)
const loading = ref(false)
const error = ref('')
const totalSlices = ref(0)
const isFocused = ref(false)
const isDragging = ref(false)

// 首次加载自动居中标记：每次 case/exp/plane 变化时重置
const hasAutoCentered = ref(false)

const sliceCache = new Map<string, SliceData>()
let debounceTimer: ReturnType<typeof setTimeout> | null = null
// 请求序号：防止快速滚动时旧请求覆盖新请求（竞态条件）
let requestSeq = 0

const planeLabel = computed(() => {
  const map: Record<string, string> = { axial: '横断面', sagittal: '矢状面', coronal: '冠状面' }
  return map[props.plane] ?? props.plane
})

// 颜色映射用设计令牌中的肿瘤区域色
const labelColors: Record<number, [number, number, number]> = {
  0: [255, 255, 255],   // 背景 白色
  1: [176, 52, 30],     // NCR/NET var(--region-ncr) #B0341E
  2: [47, 122, 62],     // Edema var(--region-edema) #2F7A3E
  3: [40, 86, 160],     // ET var(--region-et) #2856A0
}

function labelColor(label: number): [number, number, number] {
  return labelColors[label] ?? [255, 255, 255]
}

// 供父组件截取当前画布快照（用于 AI 解读等场景）；并暴露总切片数供 AI 弹窗翻页用
function getSnapshot(): string | null {
  if (!canvasRef.value || !sliceData.value) return null
  return canvasRef.value.toDataURL('image/png')
}

defineExpose({ getSnapshot, totalSlices })

function loadSlice(debounce = true) {
  if (!props.caseId || !props.expId) return
  if (debounceTimer) clearTimeout(debounceTimer)
  const doLoad = async () => {
    const cacheKey = `${props.plane}:${props.sliceIndex}:${props.modality}`
    // 检查缓存
    const cached = sliceCache.get(cacheKey)
    if (cached) {
      sliceData.value = cached
      totalSlices.value = cached.total_slices
      // 首次加载自动跳到中间切片（避免初始 slice 64 落在空气层）
      if (!hasAutoCentered.value && shouldAutoCenter(props.sliceIndex, totalSlices.value)) {
        hasAutoCentered.value = true
        emit('update:sliceIndex', Math.floor(totalSlices.value / 2))
        return
      }
      await nextTick()
      renderSlice()
      preloadAdjacentSlices(props.sliceIndex)
      return
    }
    // 加载时显示 loading 浮层
    loading.value = true
    error.value = ''
    // 分配新请求序号，过期请求将被丢弃
    const seq = ++requestSeq
    try {
      const data = await fetchSlice(props.caseId, props.expId, props.plane, props.sliceIndex, props.modality)
      // 竞态保护：若期间已有更新的请求，丢弃本次结果
      if (seq !== requestSeq) return
      sliceCache.set(cacheKey, data)
      sliceData.value = data
      totalSlices.value = data.total_slices
      // 首次加载自动跳到中间切片（避免初始 slice 64 落在空气层）
      if (!hasAutoCentered.value && shouldAutoCenter(props.sliceIndex, totalSlices.value)) {
        hasAutoCentered.value = true
        emit('update:sliceIndex', Math.floor(totalSlices.value / 2))
        loading.value = false
        return
      }
      hasAutoCentered.value = true
      await nextTick()
      renderSlice()
      preloadAdjacentSlices(props.sliceIndex)
    } catch (e: any) {
      if (seq !== requestSeq) return
      error.value = e?.message || '加载切片失败'
      sliceData.value = null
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

// 判断是否需要自动居中：切片索引超出范围，或偏离中点过远（>40% 范围）
function shouldAutoCenter(currentIndex: number, total: number): boolean {
  if (total <= 0) return false
  if (currentIndex < 0 || currentIndex >= total) return true
  const center = Math.floor(total / 2)
  // 仅在偏离中点超过 40% 时才自动居中，避免覆盖用户手动滚动
  return Math.abs(currentIndex - center) > Math.floor(total * 0.4)
}

async function preloadAdjacentSlices(currentIndex: number) {
  const indices = [currentIndex - 1, currentIndex + 1]
  for (const idx of indices) {
    if (idx < 0 || idx >= totalSlices.value) continue
    const cacheKey = `${props.plane}:${idx}:${props.modality}`
    if (sliceCache.has(cacheKey)) continue
    try {
      const data = await fetchSlice(props.caseId, props.expId, props.plane, idx, props.modality)
      sliceCache.set(cacheKey, data)
    } catch {
      // 预加载失败静默忽略
    }
  }
}

function renderSlice() {
  const canvas = canvasRef.value
  if (!canvas || !sliceData.value) return

  requestAnimationFrame(() => {
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const data = sliceData.value
    if (!data) return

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

    const alpha = props.opacity
    const showPred = props.showPrediction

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
          if (showPred) {
            const pred = prediction[y]?.[x] ?? 0
            if (pred !== 0) {
              const predColor = colorTable[pred] || colorTable[0]
              pixels[idx] = (pixels[idx] * (1 - alpha) + predColor[0] * alpha) | 0
              pixels[idx + 1] = (pixels[idx + 1] * (1 - alpha) + predColor[1] * alpha) | 0
              pixels[idx + 2] = (pixels[idx + 2] * (1 - alpha) + predColor[2] * alpha) | 0
            }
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
          if (showPred && pred !== 0) {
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
  })
}

// 滚轮切换切片（含节流，避免滚轮过敏感）
let lastWheelTime = 0
function onWheel(e: WheelEvent) {
  if (totalSlices.value <= 1) return
  // 节流：60ms 内只响应一次滚轮事件
  const now = Date.now()
  if (now - lastWheelTime < 60) return
  lastWheelTime = now

  const delta = e.deltaY > 0 ? 1 : -1
  const next = Math.max(0, Math.min(totalSlices.value - 1, props.sliceIndex + delta))
  if (next !== props.sliceIndex) {
    emit('update:sliceIndex', next)
  }
}

// 滑块拖动
function onSliderChange(val: number) {
  if (val !== props.sliceIndex) {
    emit('update:sliceIndex', val)
  }
}

// 键盘快捷键：←→ 步进 1，PageUp/PageDown 步进 5，Home/End 跳到首尾
function onKeydown(e: KeyboardEvent) {
  if (totalSlices.value <= 1) return
  let next = props.sliceIndex
  switch (e.key) {
    case 'ArrowLeft':
    case 'ArrowUp':
      next = Math.max(0, props.sliceIndex - 1)
      break
    case 'ArrowRight':
    case 'ArrowDown':
      next = Math.min(totalSlices.value - 1, props.sliceIndex + 1)
      break
    case 'PageUp':
      next = Math.max(0, props.sliceIndex - 5)
      break
    case 'PageDown':
      next = Math.min(totalSlices.value - 1, props.sliceIndex + 5)
      break
    case 'Home':
      next = 0
      break
    case 'End':
      next = totalSlices.value - 1
      break
    default:
      return
  }
  if (next !== props.sliceIndex) {
    e.preventDefault()
    emit('update:sliceIndex', next)
  }
}

watch(() => [props.caseId, props.expId], () => { sliceCache.clear(); hasAutoCentered.value = false })
watch(() => props.caseId, () => { sliceCache.clear(); hasAutoCentered.value = false; loadSlice(false) })
watch(() => props.expId, () => { sliceCache.clear(); hasAutoCentered.value = false; loadSlice(false) })
watch(() => props.plane, () => { sliceCache.clear(); hasAutoCentered.value = false; loadSlice(false) })
watch(() => props.modality, () => { sliceCache.clear(); loadSlice(false) })
watch(() => props.sliceIndex, () => loadSlice(true))
watch(() => props.opacity, () => { if (sliceData.value) requestAnimationFrame(renderSlice) })
watch(() => props.showPrediction, () => { if (sliceData.value) requestAnimationFrame(renderSlice) })

onMounted(() => loadSlice(false))
onBeforeUnmount(() => {
  if (debounceTimer) clearTimeout(debounceTimer)
})
</script>

<style scoped>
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

/* 右上角小角标加载指示器 */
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

/* 切片索引滑块（默认隐藏，悬停或拖动时显示） */
.slice-slider-bar {
  position: absolute;
  left: var(--sp-3);
  right: var(--sp-3);
  bottom: var(--sp-5);
  padding: var(--sp-2) var(--sp-3);
  background: rgba(26, 26, 26, 0.78);
  border-radius: var(--r-soft);
  opacity: 0;
  transform: translateY(8px);
  transition: opacity var(--t-fast), transform var(--t-fast);
  z-index: 4;
  pointer-events: none;
}

.slice-slider-bar.visible {
  opacity: 1;
  transform: translateY(0);
  pointer-events: auto;
}

.slice-slider-bar :deep(.el-slider__runway) {
  background-color: rgba(255, 255, 255, 0.25);
  height: 3px;
}

.slice-slider-bar :deep(.el-slider__bar) {
  background-color: #FFFFFF;
  height: 3px;
}

.slice-slider-bar :deep(.el-slider__button) {
  width: 12px;
  height: 12px;
  background-color: #FFFFFF;
  border: 2px solid var(--accent);
}
</style>
