<template>
  <div class="export">
    <div class="page-header">
      <div>
        <h2 class="page-title">报告导出</h2>
        <p class="page-desc">导出实验数据与图表，支持 CSV / LaTeX / SVG 格式</p>
      </div>
    </div>

    <!-- 实验多选 -->
    <div class="section">
      <h3 class="section-title">选择要导出的实验</h3>
      <ExperimentSelector />
    </div>

    <!-- 导出选项卡片 -->
    <div class="export-cards">
      <!-- CSV 导出 -->
      <div class="export-card">
        <div class="export-card-icon" style="background: #ecf5ff; color: #00a896">
          <el-icon :size="32"><Document /></el-icon>
        </div>
        <h4 class="export-card-title">CSV 导出</h4>
        <p class="export-card-desc">导出实验指标数据为 CSV 格式，可用 Excel 打开</p>
        <el-button
          type="primary"
          :loading="csvLoading"
          :disabled="store.selectedIds.length === 0"
          @click="handleCSVExport"
        >
          {{ csvLoading ? '下载中...' : '下载 CSV' }}
        </el-button>
      </div>

      <!-- LaTeX 导出 -->
      <div class="export-card">
        <div class="export-card-icon" style="background: #fdf6ec; color: #e6a23c">
          <el-icon :size="32"><Notebook /></el-icon>
        </div>
        <h4 class="export-card-title">LaTeX 导出</h4>
        <p class="export-card-desc">导出论文表格为 .tex 格式，可直接插入 Overleaf</p>
        <el-button
          type="warning"
          :loading="latexLoading"
          :disabled="store.selectedIds.length === 0"
          @click="handleLaTeXExport"
        >
          {{ latexLoading ? '下载中...' : '下载 LaTeX' }}
        </el-button>
      </div>

      <!-- SVG 导出 -->
      <div class="export-card">
        <div class="export-card-icon" style="background: #f0f9eb; color: #67c23a">
          <el-icon :size="32"><Picture /></el-icon>
        </div>
        <h4 class="export-card-title">SVG / PNG 导出</h4>
        <p class="export-card-desc">
          使用 ECharts 工具栏直接导出图表为 SVG 或 PNG 格式
        </p>
        <el-tag type="success" effect="plain">ECharts 内置工具</el-tag>
      </div>
    </div>

    <!-- 使用提示 -->
    <el-alert
      title="使用说明"
      type="info"
      :closable="false"
      show-icon
      class="usage-tip"
    >
      <template #default>
        <ol style="margin: 8px 0 0 16px; line-height: 1.8">
          <li>在上方选择器中勾选需要导出的实验（可多选）</li>
          <li>点击对应格式的按钮下载文件</li>
          <li>SVG/PNG 导出：鼠标悬浮在任意 ECharts 图表上，点击右上角工具栏即可保存</li>
        </ol>
      </template>
    </el-alert>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useExperimentStore } from '../stores/experiment'
import { exportCSV, exportLaTeX } from '../api/export'
import ExperimentSelector from '../components/common/ExperimentSelector.vue'

const store = useExperimentStore()
const csvLoading = ref(false)
const latexLoading = ref(false)

async function handleCSVExport() {
  if (store.selectedIds.length === 0) return
  csvLoading.value = true
  try {
    const blob = await exportCSV(store.selectedIds)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'experiments.csv'
    a.click()
    URL.revokeObjectURL(url)
  } finally {
    csvLoading.value = false
  }
}

async function handleLaTeXExport() {
  if (store.selectedIds.length === 0) return
  latexLoading.value = true
  try {
    const content = await exportLaTeX(store.selectedIds)
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'experiments.tex'
    a.click()
    URL.revokeObjectURL(url)
  } finally {
    latexLoading.value = false
  }
}
</script>

<style scoped>
.export { padding: 0 4px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.page-title { font-size: 22px; font-weight: 600; color: #303133; margin-bottom: 4px; }
.page-desc { font-size: 14px; color: #909399; margin: 0; }

.section {
  margin-bottom: 16px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.export-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.export-card {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
  transition: box-shadow 0.2s;
}

.export-card:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.export-card-icon {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.export-card-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.export-card-desc {
  font-size: 13px;
  color: #909399;
  margin: 0;
  line-height: 1.5;
}

.usage-tip {
  margin-top: 8px;
}

.usage-tip ol {
  padding-left: 20px;
}

@media (max-width: 900px) {
  .export-cards {
    grid-template-columns: 1fr;
  }
}
</style>
