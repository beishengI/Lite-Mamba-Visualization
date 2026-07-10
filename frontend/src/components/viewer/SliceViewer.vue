<template>
  <div class="slice-viewer" @wheel.prevent="onWheel">
    <div v-if="loading" class="slice-overlay">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载中...</span>
    </div>
    <div v-else-if="error" class="slice-overlay slice-error">
      <el-icon><WarningFilled /></el-icon>
      <span>{{ error }}</span>
    </div>
    <template v-else>
      <canvas ref="canvasRef" class="slice-canvas" />
      <div class="slice-info-bar">
        <span class="slice-plane-badge">{{ planeLabel }}</span>
        <span class="slice-index-text">{{ sliceIndex + 1 }} / {{ totalSlices }}</span>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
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
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const sliceData = ref<SliceData | null>(null)
const loading = ref(false)
const error = ref('')
const totalSlices = ref(0)

const sliceCache = new Map<string, SliceData>()
let debounceTimer: ReturnType<typeof setTimeout> | null = null

const planeLabel = computed(() => {
  const map: Record<string, string> = { axial: '横断面', sagittal: '矢状面', coronal: '冠状面' }
  return map[props.plane] ?? props.plane
})

const labelColors: Record<number, [number, number, number]> = {
  0: [255, 255, 255],   // 背景 白色 #FFFFFF
  1: [231, 76, 60],     // NCR/NET 红色 #E74C3C
  2: [46, 204, 113],    // Edema 绿色 #2ECC71
  3: [52, 152, 219],    // ET 蓝色 #3498DB
}

function labelColor(label: number): [number, number, number] {
  return labelColors[label] ?? [255, 255, 255]
}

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
      await nextTick()
      renderSlice()
      // 预加载相邻切片（不阻塞当前渲染）
      preloadAdjacentSlices(props.sliceIndex)
      return
    }
    loading.value = true
    error.value = ''
    try {
      const data = await fetchSlice(props.caseId, props.expId, props.plane, props.sliceIndex, props.modality)
      sliceCache.set(cacheKey, data)
      sliceData.value = data
      totalSlices.value = data.total_slices
      await nextTick()
      renderSlice()
      // 预加载相邻切片（不阻塞当前渲染）
      preloadAdjacentSlices(props.sliceIndex)
    } catch (e: any) {
      error.value = e?.message || '加载切片失败'
      sliceData.value = null
    } finally {
      loading.value = false
    }
  }
  if (debounce) {
    debounceTimer = setTimeout(doLoad, 100)
  } else {
    doLoad()
  }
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

function onWheel(e: WheelEvent) {
  if (totalSlices.value <= 1) return

  const delta = e.deltaY > 0 ? 1 : -1
  const next = Math.max(0, Math.min(totalSlices.value - 1, props.sliceIndex + delta))
  if (next !== props.sliceIndex) {
    emit('update:sliceIndex', next)
  }
}

watch(() => [props.caseId, props.expId], () => { sliceCache.clear() })
watch(() => props.caseId, () => { sliceCache.clear(); loadSlice(false) })
watch(() => props.expId, () => { sliceCache.clear(); loadSlice(false) })
watch(() => props.plane, () => { sliceCache.clear(); loadSlice(false) })
watch(() => props.modality, () => { sliceCache.clear(); loadSlice(false) })
watch(() => props.sliceIndex, () => loadSlice(true))
watch(() => props.opacity, () => { if (sliceData.value) requestAnimationFrame(renderSlice) })
watch(() => props.showPrediction, () => { if (sliceData.value) requestAnimationFrame(renderSlice) })

onMounted(() => loadSlice(false))
</script>

<style scoped>
.slice-viewer {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
  min-height: 240px;
  width: 100%;
  aspect-ratio: 1;
}

.slice-canvas {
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
  gap: 8px;
  color: #909399;
  font-size: 13px;
  background: #fafafa;
}

.slice-error {
  color: #e74c3c;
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
</style>
