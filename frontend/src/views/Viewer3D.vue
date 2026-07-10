<template>
  <div class="viewer3d-layout">
    <!-- 操作指南 -->
    <el-alert
      title="操作指南"
      type="info"
      :closable="false"
      show-icon
      class="layout-alert"
      style="margin-bottom: 0; border-radius: 6px;"
    >
      左侧选择病例 → 顶部选择实验 → 三视图滚轮浏览切片 → 底部调节叠加透明度和MRI模态
    </el-alert>

    <!-- 左侧面板: 病例列表 -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <h3>测试集病例</h3>
        <el-tag size="small" type="info">{{ cases.length }}例</el-tag>
      </div>
      <ThumbnailGrid
        :cases="cases"
        :loading="casesLoading"
        :modelValue="selectedCase"
        @update:modelValue="onSelectCase"
      />
    </aside>

    <!-- 右侧面板: 查看器 -->
    <main class="main-area">
      <!-- 顶部选择器行 -->
      <div class="toolbar">
        <div class="toolbar-group">
          <span class="toolbar-label">实验选择</span>
          <el-select
            v-model="selectedExpId"
            placeholder="选择实验"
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
              <span class="exp-id-tag">({{ exp.exp_id }})</span>
            </el-option>
          </el-select>
        </div>
        <div class="toolbar-group">
          <span class="toolbar-label">显示模式</span>
          <el-radio-group v-model="displayMode" size="small">
            <el-radio-button value="all">三视图</el-radio-button>
            <el-radio-button value="axial">横断面</el-radio-button>
            <el-radio-button value="sagittal">矢状面</el-radio-button>
            <el-radio-button value="coronal">冠状面</el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <!-- 切片查看器区域 -->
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

      <!-- 叠加控制 -->
      <OverlayControl
        v-model="overlayOpacity"
        v-model:showPrediction="showPrediction"
        v-model:modality="selectedModality"
      />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import ThumbnailGrid from '../components/viewer/ThumbnailGrid.vue'
import SliceViewer from '../components/viewer/SliceViewer.vue'
import OverlayControl from '../components/viewer/OverlayControl.vue'
import { fetchCases } from '../api/cases'
import { fetchExperiments } from '../api/experiments'
import { useViewerStore } from '../stores/viewer'
import type { Case, ExperimentWithMetric } from '../types'

const viewerStore = useViewerStore()

// ---- 病例列表 ----
const cases = ref<Case[]>([])
const casesLoading = ref(false)
const selectedCase = ref<Case | null>(null)

async function loadCases() {
  casesLoading.value = true
  try {
    const res = await fetchCases('test', 1, 50)
    cases.value = res.items
    if (res.items.length > 0 && !selectedCase.value) {
      selectedCase.value = res.items[0]
      viewerStore.setCase(res.items[0])
    }
  } finally {
    casesLoading.value = false
  }
}

function onSelectCase(c: Case) {
  selectedCase.value = c
  viewerStore.setCase(c)
  // Reset slice indices to mid-range
  sliceAxial.value = 64
  sliceSagittal.value = 64
  sliceCoronal.value = 64
}

// ---- 实验选择 ----
const experiments = ref<ExperimentWithMetric[]>([])
const expLoading = ref(false)
const selectedExpId = ref('')

async function loadExperiments() {
  expLoading.value = true
  try {
    experiments.value = await fetchExperiments()
    if (experiments.value.length > 0) {
      selectedExpId.value = experiments.value[0].exp_id
    }
  } finally {
    expLoading.value = false
  }
}

function onExpChange(expId: string) {
  viewerStore.leftExpId = expId
}

// ---- 切片索引（每个切面独立） ----
const sliceAxial = ref(64)
const sliceSagittal = ref(64)
const sliceCoronal = ref(64)

// ---- 叠加控制 ----
const overlayOpacity = ref(0.5)
const showPrediction = ref(true)
const selectedModality = ref('t1c')

// ---- 显示模式 ----
const displayMode = ref<'all' | 'axial' | 'sagittal' | 'coronal'>('all')

onMounted(() => {
  loadCases()
  loadExperiments()
})
</script>

<style scoped>
.viewer3d-layout {
  display: flex;
  flex-wrap: wrap;
  height: calc(100vh - 130px);
  gap: 0;
  background: #f5f7fa;
}

.layout-alert {
  flex-basis: 100%;
}

/* 左侧边栏 */
.sidebar {
  width: 280px;
  min-width: 280px;
  display: flex;
  flex-direction: column;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-bottom: 1px solid #e4e7ed;
}

.sidebar-header h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

/* 右侧主区域 */
.main-area {
  flex: 1;
  margin-left: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

/* 顶部工具栏 */
.toolbar {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 8px 14px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  flex-wrap: wrap;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.toolbar-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.exp-id-tag {
  color: #909399;
  font-size: 11px;
  margin-left: 2px;
}

/* 查看器网格 */
.viewer-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  min-height: 0;
}

.viewer-grid.single {
  grid-template-columns: 1fr;
}

.viewer-grid :deep(.focused) {
  border-color: #00a896;
  box-shadow: 0 0 0 2px rgba(0, 168, 150, 0.2);
}
</style>
