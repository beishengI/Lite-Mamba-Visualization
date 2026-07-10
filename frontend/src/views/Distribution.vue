<template>
  <div class="distribution">
    <div class="page-header">
      <div>
        <h2 class="page-title">指标分布分析</h2>
        <p class="page-desc">251 例测试集上 Dice / HD95 的分布</p>
      </div>
      <el-select
        v-model="selectedExpId"
        style="width: 240px"
        @change="loadData"
        :loading="loading"
        placeholder="选择实验"
        clearable
      >
        <el-option
          v-for="exp in store.experiments"
          :key="exp.exp_id"
          :label="`${exp.exp_id} - ${exp.model_name}`"
          :value="exp.exp_id"
        />
      </el-select>
    </div>

    <!-- 页面说明 -->
    <el-alert title="选择实验查看251例测试集的Dice/HD95分布统计" type="info" :closable="false" show-icon style="margin-bottom: 16px" />

    <!-- 分布直方图 -->
    <div class="charts-row">
      <div class="chart-card">
        <h3 class="section-title">Dice 分布直方图</h3>
        <VChart class="chart" :option="diceHistogramOption" autoresize />
      </div>
      <div class="chart-card">
        <h3 class="section-title">HD95 分布直方图</h3>
        <VChart class="chart" :option="hd95HistogramOption" autoresize />
      </div>
    </div>

    <!-- 箱线图 -->
    <div class="chart-card full-width">
      <h3 class="section-title">各区域 HD95 箱线图</h3>
      <VChart class="chart" :option="boxPlotOption" autoresize />
    </div>

    <!-- 统计摘要卡片 -->
    <div class="summary-cards" v-if="summary.length > 0">
      <MetricCard
        v-for="card in summary"
        :key="card.title"
        :title="card.title"
        :value="card.value"
        :unit="card.unit"
        :color="card.color"
        :icon="card.icon"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import 'echarts'
import { useExperimentStore } from '../stores/experiment'
import { fetchPerCaseMetrics } from '../api/metrics'
import type { PerCaseMetric } from '../types'
import MetricCard from '../components/common/MetricCard.vue'

const store = useExperimentStore()
const selectedExpId = ref('E016')
const metrics = ref<PerCaseMetric[]>([])
const loading = ref(false)

onMounted(async () => {
  await store.loadExperiments()
  // 默认选中 E016
  if (store.experiments.some((e) => e.exp_id === 'E016')) {
    selectedExpId.value = 'E016'
  } else if (store.experiments.length > 0) {
    selectedExpId.value = store.experiments[0].exp_id
  }
  await loadData()
})

async function loadData() {
  if (!selectedExpId.value) {
    metrics.value = []
    return
  }
  loading.value = true
  try {
    metrics.value = await fetchPerCaseMetrics(selectedExpId.value)
  } finally {
    loading.value = false
  }
}

// ----- 直方图通用逻辑 -----
function computeHistogram(values: number[], bins = 20) {
  if (values.length === 0) return { labels: [] as string[], counts: [] as number[] }
  const min = Math.min(...values)
  const max = Math.max(...values)
  const binWidth = (max - min) / bins
  const counts = new Array(bins).fill(0)
  for (const v of values) {
    const idx = Math.min(Math.floor((v - min) / binWidth), bins - 1)
    counts[idx]++
  }
  const labels = counts.map((_, i) => {
    const lo = (min + i * binWidth).toFixed(3)
    const hi = (min + (i + 1) * binWidth).toFixed(3)
    return `${lo}-${hi}`
  })
  return { labels, counts }
}

function makeHistogramOption(
  _title: string,
  values: number[],
  color: string
) {
  const { labels, counts } = computeHistogram(values)
  return {
    tooltip: { trigger: 'axis' as const, axisPointer: { type: 'shadow' as const } },
    grid: { left: 50, right: 16, top: 4, bottom: 40 },
    xAxis: {
      type: 'category' as const,
      data: labels,
      axisLabel: { rotate: 45, fontSize: 10, interval: 1 },
    },
    yAxis: { type: 'value' as const, name: '频数' },
    series: [
      {
        type: 'bar' as const,
        data: counts,
        itemStyle: { color, borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 28,
      },
    ],
  }
}

const diceValues = computed(() =>
  metrics.value.map((m) => m.dice).filter((v) => v != null && !isNaN(v))
)

const hd95Values = computed(() =>
  metrics.value.map((m) => m.hd95).filter((v) => v != null && !isNaN(v))
)

const diceHistogramOption = computed(() =>
  makeHistogramOption('Dice', diceValues.value, '#00a896')
)

const hd95HistogramOption = computed(() =>
  makeHistogramOption('HD95', hd95Values.value, '#e6a23c')
)

// ----- 箱线图 -----
type FiveNum = [number, number, number, number, number]

function fiveNumberSummary(values: number[]): FiveNum {
  const sorted = [...values].sort((a, b) => a - b)
  const len = sorted.length
  return [
    sorted[0],
    sorted[Math.floor(len * 0.25)],
    sorted[Math.floor(len * 0.5)],
    sorted[Math.floor(len * 0.75)],
    sorted[len - 1],
  ]
}

const regionOrder = ['TC', 'WT', 'ET'] as const
const regionColors: Record<string, string> = {
  TC: '#00a896',
  WT: '#67c23a',
  ET: '#e6a23c',
}

const boxPlotData = computed(() => {
  return regionOrder.map((region) => {
    const vals = metrics.value
      .filter((m) => m.region === region)
      .map((m) => m.hd95)
      .filter((v) => v != null && !isNaN(v))
    return vals.length > 0 ? fiveNumberSummary(vals) : [0, 0, 0, 0, 0]
  })
})

const boxPlotOption = computed(() => ({
  tooltip: { trigger: 'item' as const },
  grid: { left: 50, right: 24, top: 8, bottom: 28 },
  xAxis: {
    type: 'category' as const,
    data: regionOrder.map((r) => `${r} - HD95`),
  },
  yAxis: { type: 'value' as const, name: 'HD95 (mm)' },
  series: [
    {
      type: 'boxplot' as const,
      data: boxPlotData.value,
      itemStyle: {
        color: (params: { dataIndex: number }) =>
          regionColors[regionOrder[params.dataIndex]] || '#00a896',
      },
      boxWidth: [20, 60],
    },
  ],
}))

// ----- 统计摘要卡片 -----
type CardInfo = {
  title: string
  value: number | string
  unit: string
  color: string
  icon: string
}

const summary = computed<CardInfo[]>(() => {
  const allDice = diceValues.value
  const allHd95 = hd95Values.value
  if (allDice.length === 0) return []
  const diceMean = allDice.reduce((a, b) => a + b, 0) / allDice.length
  const diceStd = Math.sqrt(
    allDice.reduce((sum, v) => sum + (v - diceMean) ** 2, 0) / allDice.length
  )
  const diceSorted = [...allDice].sort((a, b) => a - b)
  const diceMedian = diceSorted[Math.floor(diceSorted.length / 2)]
  const diceMin = diceSorted[0]
  const diceMax = diceSorted[diceSorted.length - 1]

  const hd95Mean = allHd95.reduce((a, b) => a + b, 0) / allHd95.length
  const hd95Sorted = [...allHd95].sort((a, b) => a - b)
  const hd95Median = hd95Sorted[Math.floor(hd95Sorted.length / 2)]
  const hd95Min = hd95Sorted[0]
  const hd95Max = hd95Sorted[hd95Sorted.length - 1]

  return [
    { title: 'Dice 均值', value: diceMean, unit: '', color: '#00a896', icon: 'DataAnalysis' },
    { title: 'Dice 标准差', value: diceStd, unit: '', color: '#909399', icon: 'DataBoard' },
    { title: 'Dice 中位数', value: diceMedian, unit: '', color: '#67c23a', icon: 'TrendCharts' },
    { title: 'Dice 最小', value: diceMin, unit: '', color: '#e6a23c', icon: 'Bottom' },
    { title: 'Dice 最大', value: diceMax, unit: '', color: '#f56c6c', icon: 'Top' },
    { title: 'HD95 均值', value: hd95Mean, unit: 'mm', color: '#00a896', icon: 'DataAnalysis' },
    { title: 'HD95 中位数', value: hd95Median, unit: 'mm', color: '#67c23a', icon: 'TrendCharts' },
    { title: 'HD95 最小', value: hd95Min, unit: 'mm', color: '#e6a23c', icon: 'Bottom' },
    { title: 'HD95 最大', value: hd95Max, unit: 'mm', color: '#f56c6c', icon: 'Top' },
  ]
})
</script>

<style scoped>
.distribution { padding: 0 4px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.page-title { font-size: 22px; font-weight: 600; color: #303133; margin-bottom: 4px; }
.page-desc { font-size: 14px; color: #909399; margin: 0; }

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.chart-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
}

.chart-card.full-width {
  grid-column: 1 / -1;
}

.chart {
  height: 360px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
  margin-top: 8px;
}
</style>
