<template>
  <div class="dashboard">
    <!-- 页面标题 -->
    <div class="page-header">
      <div>
        <h2 class="page-title">医疗诊断辅助 — 实验综合分析</h2>
        <p class="page-desc">Lite-Mamba 脑肿瘤分割模型全面性能评估与可视化诊断</p>
      </div>
      <el-tag type="info" effect="plain" size="small">
        已加载 {{ store.experiments.length }} 个实验
      </el-tag>
    </div>

    <!-- 摘要统计卡片 -->
    <div class="summary-cards" v-if="summaryCards.length > 0">
      <MetricCard
        v-for="card in summaryCards"
        :key="card.title"
        :title="card.title"
        :value="card.value"
        :unit="card.unit"
        :color="card.color"
        :icon="card.icon"
      />
    </div>

    <!-- 诊断辅助图例 -->
    <div class="diagnostic-legend">
      <span class="legend-title">肿瘤区域标签：</span>
      <span class="legend-item"><span class="legend-color" style="background: #E74C3C"></span> NCR/NET (标签1)</span>
      <span class="legend-item"><span class="legend-color" style="background: #2ECC71"></span> Edema (标签2)</span>
      <span class="legend-item"><span class="legend-color" style="background: #3498DB"></span> ET 增强肿瘤 (标签3)</span>
      <span class="legend-divider">|</span>
      <span class="legend-item"><strong>TC</strong> = 标签1+3 (肿瘤核心)</span>
      <span class="legend-item"><strong>WT</strong> = 标签1+2+3 (全肿瘤)</span>
      <span class="legend-item"><strong>ET</strong> = 标签3 (增强肿瘤)</span>
    </div>

    <!-- 页面说明 -->
    <el-alert title="Lite-Mamba脑肿瘤分割实验综合总览：包含指标对比、消融分析、推理效率和病例切片查看" type="info" :closable="false" show-icon style="margin-bottom: 16px" />

    <!-- Section 1: 实验指标综合对比表 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <div class="card-header" @click="expandedSections.table = !expandedSections.table">
          <span class="card-title">① 实验指标综合对比</span>
          <el-icon class="toggle-icon" :class="{ rotated: expandedSections.table }"><ArrowDown /></el-icon>
        </div>
      </template>
      <el-collapse-transition>
        <div v-show="expandedSections.table">
          <el-tabs v-model="activeTab" class="group-tabs" @tab-change="handleTabChange">
            <el-tab-pane label="全部" name="all" />
            <el-tab-pane label="基线模型" name="baseline" />
            <el-tab-pane label="宽度消融" name="width" />
            <el-tab-pane label="模块消融" name="ablation" />
            <el-tab-pane label="SOTA对比" name="comparison" />
            <el-tab-pane label="最终模型" name="final" />
          </el-tabs>
          <MetricsTable :experiments="displayExperiments" :loading="store.loading" />
        </div>
      </el-collapse-transition>
    </el-card>

    <!-- Section 2: 消融实验分析 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <div class="card-header" @click="expandedSections.ablation = !expandedSections.ablation">
          <span class="card-title">② 消融实验分析（E005–E010）</span>
          <el-icon class="toggle-icon" :class="{ rotated: expandedSections.ablation }"><ArrowDown /></el-icon>
        </div>
      </template>
      <el-collapse-transition>
        <div v-show="expandedSections.ablation">
          <p class="section-desc">MAS → HLMCB → SE → AGD → Selective Mamba 逐步消融，ΔDice 累积瀑布图</p>
          <AblationWaterfall :data="ablationData" />
        </div>
      </el-collapse-transition>
    </el-card>

    <!-- Section 3: 模型对比图表 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <div class="card-header" @click="expandedSections.comparison = !expandedSections.comparison">
          <span class="card-title">③ Dice / HD95 分组对比</span>
          <el-icon class="toggle-icon" :class="{ rotated: expandedSections.comparison }"><ArrowDown /></el-icon>
        </div>
      </template>
      <el-collapse-transition>
        <div v-show="expandedSections.comparison">
          <div class="charts-row">
            <div class="chart-col"><DiceBarChart :experiments="displayExperiments" /></div>
            <div class="chart-col"><HD95BarChart :experiments="displayExperiments" /></div>
          </div>
        </div>
      </el-collapse-transition>
    </el-card>

    <!-- Section 4: 推理效率分析 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <div class="card-header" @click="expandedSections.inference = !expandedSections.inference">
          <span class="card-title">④ 推理效率分析（GN → Dense BN → Sparse BN）</span>
          <el-icon class="toggle-icon" :class="{ rotated: expandedSections.inference }"><ArrowDown /></el-icon>
        </div>
      </template>
      <el-collapse-transition>
        <div v-show="expandedSections.inference">
          <div class="charts-row">
            <div class="chart-col">
              <h4 class="sub-title">推理时间优化路径（瀑布图）</h4>
              <VChart class="chart" :option="inferenceWaterfallOption" autoresize />
            </div>
            <div class="chart-col">
              <h4 class="sub-title">推理效率条形图</h4>
              <VChart class="chart" :option="inferenceBarOption" autoresize />
            </div>
          </div>
        </div>
      </el-collapse-transition>
    </el-card>

    <!-- Section 5: 病例切片查看 -->
    <el-card class="section-card" shadow="never">
      <template #header>
        <div class="card-header" @click="expandedSections.viewer = !expandedSections.viewer">
          <span class="card-title">⑤ 病例切片查看（辅助诊断）</span>
          <el-icon class="toggle-icon" :class="{ rotated: expandedSections.viewer }"><ArrowDown /></el-icon>
        </div>
      </template>
      <el-collapse-transition>
        <div v-if="expandedSections.viewer">
          <div class="viewer-toolbar">
            <el-select v-model="selectedCase" placeholder="选择病例" size="small" style="width: 220px" @change="onCaseChange">
              <el-option v-for="c in cases" :key="c.case_id" :label="c.case_id" :value="c" />
            </el-select>
            <el-select v-model="selectedExpId" placeholder="选择实验" size="small" style="width: 200px">
              <el-option v-for="exp in store.experiments" :key="exp.exp_id" :label="`${exp.exp_id} ${exp.model_name}`" :value="exp.exp_id" />
            </el-select>
            <el-radio-group v-model="displayMode" size="small">
              <el-radio-button value="all">三视图</el-radio-button>
              <el-radio-button value="axial">横断面</el-radio-button>
              <el-radio-button value="sagittal">矢状面</el-radio-button>
              <el-radio-button value="coronal">冠状面</el-radio-button>
            </el-radio-group>
          </div>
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
            />
          </div>
          <OverlayControl v-model="overlayOpacity" v-model:showPrediction="showPrediction" v-model:modality="selectedModality" />
        </div>
      </el-collapse-transition>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import 'echarts'
import { ArrowDown } from '@element-plus/icons-vue'
import { useExperimentStore } from '../stores/experiment'
import type { ExperimentWithMetric, AblationResult, Case } from '../types'
import MetricCard from '../components/common/MetricCard.vue'
import MetricsTable from '../components/charts/MetricsTable.vue'
import DiceBarChart from '../components/charts/DiceBarChart.vue'
import HD95BarChart from '../components/charts/HD95BarChart.vue'
import AblationWaterfall from '../components/charts/AblationWaterfall.vue'
import SliceViewer from '../components/viewer/SliceViewer.vue'
import OverlayControl from '../components/viewer/OverlayControl.vue'
import { fetchAblationData } from '../api/experiments'
import { fetchCases } from '../api/cases'

const store = useExperimentStore()
const activeTab = ref('all')

// 消融实验数据
const ablationData = ref<AblationResult[]>([])

// 病例切片查看
const cases = ref<Case[]>([])
const selectedCase = ref<Case | null>(null)
const selectedExpId = ref('')
const sliceAxial = ref(64)
const sliceSagittal = ref(64)
const sliceCoronal = ref(64)
const overlayOpacity = ref(0.5)
const showPrediction = ref(true)
const selectedModality = ref('t1c')
const displayMode = ref<'all' | 'axial' | 'sagittal' | 'coronal'>('all')

// 展开状态（可折叠 Sections）
const expandedSections = ref({
  table: true,
  ablation: true,
  comparison: true,
  inference: true,
  viewer: true,
})

onMounted(async () => {
  await store.loadExperiments()
  if (!selectedExpId.value && store.experiments.length > 0) {
    selectedExpId.value = store.experiments[0].exp_id
  }
  loadAblationData()
  await loadCases()
})

function handleTabChange(tabName: string) {
  if (tabName === 'all') {
    store.loadExperiments()
  } else {
    store.loadExperiments(tabName)
  }
}

const displayExperiments = computed(() => {
  if (activeTab.value === 'all') return store.experiments
  return store.experiments.filter((e: ExperimentWithMetric) => e.exp_group === activeTab.value)
})

type CardInfo = {
  title: string
  value: number | string
  unit: string
  color: string
  icon: string
}

const summaryCards = computed<CardInfo[]>(() => {
  const all = store.experiments
  if (all.length === 0) return []

  const cards: CardInfo[] = []

  // 最佳 Dice (highest dice_avg)
  const bestDice = all.reduce((best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
    (curr.metric?.dice_avg ?? 0) > (best.metric?.dice_avg ?? 0) ? curr : best
  )
  cards.push({
    title: `最佳 Dice — ${bestDice.exp_id} ${bestDice.model_name}`,
    value: bestDice.metric?.dice_avg ?? 0,
    unit: '',
    color: '#67c23a',
    icon: 'Top',
  })

  // 最少参数量
  const smallestParams = all.reduce((best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
    (curr.metric?.params_m ?? Infinity) < (best.metric?.params_m ?? Infinity) ? curr : best
  )
  cards.push({
    title: `最少参数量 — ${smallestParams.exp_id} ${smallestParams.model_name}`,
    value: smallestParams.metric?.params_m ?? 0,
    unit: 'M',
    color: '#00a896',
    icon: 'Coin',
  })

  // 最快推理 (highest FPS)
  const fastest = all.reduce((best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
    (curr.metric?.fps ?? 0) > (best.metric?.fps ?? 0) ? curr : best
  )
  cards.push({
    title: `最快推理 — ${fastest.exp_id} ${fastest.model_name}`,
    value: fastest.metric?.fps ?? 0,
    unit: 'FPS',
    color: '#e6a23c',
    icon: 'Lightning',
  })

  // 最佳 HD95 (lowest hd95_avg)
  const bestHD95 = all.reduce((best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
    (curr.metric?.hd95_avg ?? Infinity) < (best.metric?.hd95_avg ?? Infinity) ? curr : best
  )
  cards.push({
    title: `最佳 HD95 — ${bestHD95.exp_id} ${bestHD95.model_name}`,
    value: bestHD95.metric?.hd95_avg ?? 0,
    unit: '',
    color: '#f56c6c',
    icon: 'Aim',
  })

  return cards
})

// ----- 数据加载 -----
async function loadAblationData() {
  try {
    ablationData.value = await fetchAblationData()
  } catch (e) {
    console.error('加载消融数据失败:', e)
  }
}

async function loadCases() {
  try {
    const res = await fetchCases('test', 1, 20)
    cases.value = res.items
    if (res.items.length > 0 && !selectedCase.value) {
      selectedCase.value = res.items[0]
    }
  } catch (e) {
    console.error('加载病例列表失败:', e)
  }
}

function onCaseChange(c: Case) {
  selectedCase.value = c
  sliceAxial.value = 64
  sliceSagittal.value = 64
  sliceCoronal.value = 64
}

// ----- 推理效率分析 -----
const expMap = computed(() => {
  const map: Record<string, ExperimentWithMetric> = {}
  for (const exp of store.experiments) {
    map[exp.exp_id] = exp
  }
  return map
})

const inferenceWaterfallOption = computed(() => {
  const e001 = expMap.value['E001']
  const e002 = expMap.value['E002']
  const e016 = expMap.value['E016']
  const t1 = e001?.metric?.inference_time_s
  const t2 = e016?.metric?.inference_time_s
  const t3 = e002?.metric?.inference_time_s
  const labels = ['GN (E001)', 'Dense BN (E016)', 'Sparse BN (E002)']
  const colors = ['#909399', '#e6a23c', '#67c23a']
  if (t1 == null || t2 == null || t3 == null) {
    return {
      title: {
        text: '数据加载中...',
        left: 'center',
        top: 'center',
        textStyle: { fontSize: 14, color: '#909399' },
      },
      xAxis: { type: 'category' as const, data: labels },
      yAxis: { type: 'value' as const },
      series: [] as never[],
    }
  }
  const base: number[] = []
  const values: number[] = []
  const allValues = [t1, t2 - t1, t3 - t2]
  let running = 0
  for (let i = 0; i < allValues.length; i++) {
    const delta = allValues[i]
    if (delta >= 0) {
      base.push(running)
      values.push(delta)
    } else {
      base.push(running + delta)
      values.push(-delta)
    }
    running += delta
  }
  return {
    tooltip: {
      trigger: 'axis' as const,
      formatter: (params: any[]) => {
        const bar = params.find((p) => p.seriesName === '变化量')
        if (!bar) return ''
        return `${bar.axisValueLabel}<br/>推理时间: ${Math.abs(bar.value ?? 0).toFixed(3)}s`
      },
    },
    grid: { left: 60, right: 24, top: 12, bottom: 28 },
    xAxis: {
      type: 'category' as const,
      data: labels,
      axisLabel: { fontWeight: 'bold' as const },
    },
    yAxis: { type: 'value' as const, name: '推理时间 (s)' },
    series: [
      {
        name: '基底',
        type: 'bar' as const,
        stack: 'waterfall',
        data: base,
        itemStyle: { color: 'transparent' },
        barMaxWidth: 60,
        emphasis: { itemStyle: { color: 'transparent' } },
      },
      {
        name: '变化量',
        type: 'bar' as const,
        stack: 'waterfall',
        data: values.map((v, i) => ({
          value: v,
          itemStyle: {
            color: colors[i],
            borderRadius: v >= 0 ? [4, 4, 0, 0] : [0, 0, 4, 4],
          },
        })),
        barMaxWidth: 60,
        label: {
          show: true,
          position: 'top',
          formatter: (p: any) => `${Math.abs(p.value).toFixed(3)}s`,
          fontSize: 11,
        },
      },
      {
        name: '累计',
        type: 'line' as const,
        data: [t1, t2, t3].map((v) => ({
          value: v,
          symbol: 'circle',
          symbolSize: 8,
        })),
        lineStyle: { type: 'dashed' as const, color: '#00a896', width: 2 },
        itemStyle: { color: '#00a896' },
        smooth: false,
        showSymbol: true,
        label: {
          show: true,
          position: 'bottom',
          formatter: (p: any) => `${p.value.toFixed(3)}s`,
          fontSize: 11,
          color: '#00a896',
        },
      },
    ],
  }
})

const inferenceBarOption = computed(() => {
  const ids = ['E001', 'E002', 'E016']
  const labels = ids.map((id) => {
    const exp = expMap.value[id]
    const name = id === 'E001' ? 'GN' : id === 'E002' ? 'Sparse BN' : 'Dense BN'
    return `${id}\n${exp?.model_name ?? name}`
  })
  const timeData = ids.map((id) => expMap.value[id]?.metric?.inference_time_s ?? 0)
  const fpsData = ids.map((id) => expMap.value[id]?.metric?.fps ?? 0)
  const memData = ids.map((id) => expMap.value[id]?.metric?.gpu_memory_gb ?? 0)
  return {
    tooltip: { trigger: 'axis' as const },
    legend: { bottom: 0, data: ['推理时间 (s)', 'FPS', '显存 (GB)'] },
    grid: { left: 55, right: 24, top: 12, bottom: 48 },
    xAxis: { type: 'category' as const, data: labels },
    yAxis: [
      { type: 'value' as const, name: '推理时间 (s) / FPS' },
      { type: 'value' as const, name: '显存 (GB)', splitLine: { show: false } },
    ],
    series: [
      {
        name: '推理时间 (s)',
        type: 'bar' as const,
        data: timeData,
        itemStyle: { color: '#00a896', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 0,
      },
      {
        name: 'FPS',
        type: 'bar' as const,
        data: fpsData,
        itemStyle: { color: '#67c23a', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 0,
      },
      {
        name: '显存 (GB)',
        type: 'bar' as const,
        data: memData,
        itemStyle: { color: '#e6a23c', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 1,
      },
    ],
  }
})
</script>

<style scoped>
.dashboard {
  padding: 0 4px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.page-title {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.page-desc {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

.group-tabs {
  margin-bottom: 12px;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.chart-col {
  min-width: 0;
}

/* Section 卡片 */
.section-card {
  margin-bottom: 16px;
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
  user-select: none;
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.toggle-icon {
  transition: transform 0.3s;
  color: #909399;
}

.toggle-icon.rotated {
  transform: rotate(180deg);
}

.section-desc {
  font-size: 13px;
  color: #909399;
  margin: 0 0 12px 0;
}

.sub-title {
  font-size: 14px;
  font-weight: 600;
  color: #606266;
  margin: 0 0 8px 0;
}

.chart {
  height: 350px;
}

/* 诊断辅助图例 */
.diagnostic-legend {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding: 10px 16px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 13px;
  color: #606266;
}

.legend-title {
  font-weight: 600;
  color: #303133;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.legend-color {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.legend-divider {
  color: #dcdfe6;
  margin: 0 4px;
}

/* 病例切片查看 */
.viewer-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.viewer-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-bottom: 12px;
}

.viewer-grid.single {
  grid-template-columns: 1fr;
}
</style>
