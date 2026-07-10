<template>
  <div class="inference" v-loading="loading">
    <div class="page-header">
      <div>
        <h2 class="page-title">推理效率分析</h2>
        <p class="page-desc">GN → Dense BN → Sparse BN 推理时间对比</p>
      </div>
      <el-tag type="info" effect="plain" size="small">
        展示 E001 / E002 / E016 三项关键指标
      </el-tag>
    </div>

    <!-- 页面说明 -->
    <el-alert title="对比GN/Dense BN/Sparse BN三种归一化策略的推理效率，瀑布图展示推理时间优化路径" type="info" :closable="false" show-icon style="margin-bottom: 16px" />

    <el-alert v-if="error" type="error" :title="error" show-icon :closable="false" style="margin-bottom: 16px" />

    <div v-if="!error && experiments.length > 0">
      <!-- 推理时间瀑布图 -->
      <div class="chart-card">
        <h3 class="section-title">推理时间优化路径（瀑布图）</h3>
        <VChart class="chart" :option="waterfallOption" autoresize />
      </div>

      <!-- 三项指标对比表 -->
      <div class="chart-card">
        <h3 class="section-title">E001 / E002 / E016 指标对比</h3>
        <el-table :data="tableData" border stripe size="small" style="width: 100%">
          <el-table-column prop="expId" label="实验编号" width="110" />
          <el-table-column prop="modelName" label="归一化策略" min-width="160" />
          <el-table-column prop="inferenceTime" label="推理时间 (s)" width="130" :formatter="fmtNum" />
          <el-table-column prop="fps" label="FPS" width="110" :formatter="fmtNum" />
          <el-table-column prop="gpuMem" label="显存占用 (GB)" width="140" :formatter="fmtNum" />
        </el-table>
      </div>

      <!-- 推理时间条形图 -->
      <div class="chart-card">
        <h3 class="section-title">推理时间条形图（按实验分组）</h3>
        <VChart class="chart" :option="barChartOption" autoresize />
      </div>
    </div>

    <el-empty v-if="!loading && !error && experiments.length === 0" description="暂无实验数据" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import 'echarts'
import { fetchExperiments } from '../api/experiments'
import type { ExperimentWithMetric } from '../types'

const loading = ref(false)
const error = ref('')
const experiments = ref<ExperimentWithMetric[]>([])

onMounted(async () => {
  loading.value = true
  error.value = ''
  try {
    experiments.value = await fetchExperiments()
  } catch (e: any) {
    error.value = e?.message || '数据加载失败，请检查后端服务是否正常运行'
    console.error('加载实验数据失败:', e)
  } finally {
    loading.value = false
  }
})

// ----- 提取目标实验 -----
const expMap = computed(() => {
  const map: Record<string, ExperimentWithMetric> = {}
  for (const exp of experiments.value) {
    map[exp.exp_id] = exp
  }
  return map
})

const e001 = computed(() => expMap.value['E001'])
const e002 = computed(() => expMap.value['E002'])
const e016 = computed(() => expMap.value['E016'])

// ----- 对比表数据 -----
interface TableRow {
  expId: string
  modelName: string
  inferenceTime: number | null
  fps: number | null
  gpuMem: number | null
}

const tableData = computed<TableRow[]>(() => {
  const ids = ['E001', 'E002', 'E016']
  return ids.map((id) => {
    const exp = expMap.value[id]
    return {
      expId: id,
      modelName: exp?.model_name ?? (id === 'E001' ? 'GN-Baseline' : id === 'E002' ? 'Sparse BN' : 'Dense BN'),
      inferenceTime: exp?.metric?.inference_time_s ?? null,
      fps: exp?.metric?.fps ?? null,
      gpuMem: exp?.metric?.gpu_memory_gb ?? null,
    }
  })
})

function fmtNum(_row: any, _col: any, val: number): string {
  if (val == null || typeof val !== 'number') return '-'
  return val.toFixed(4)
}

// ----- 瀑布图 -----
const waterfallOption = computed(() => {
  const t1 = e001.value?.metric?.inference_time_s
  const t2 = e016.value?.metric?.inference_time_s
  const t3 = e002.value?.metric?.inference_time_s

  const labels = ['GN (E001)', 'Dense BN (E016)', 'Sparse BN (E002)']
  const colors = ['#909399', '#e6a23c', '#67c23a']

  if (t1 == null || isNaN(t1) || t2 == null || isNaN(t2) || t3 == null || isNaN(t3)) {
    return {
      title: { text: '数据加载中...', left: 'center', top: 'center', textStyle: { fontSize: 14, color: '#909399' } },
      xAxis: { type: 'category', data: labels },
      yAxis: { type: 'value' },
      series: [],
    }
  }

  // base series: running total before each bar
  // value series: visible change (positive or negative)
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
      trigger: 'axis',
      formatter: (params: any[]) => {
        const bar = params.find((p) => p.seriesName === '变化量')
        if (!bar) return ''
        return `${bar.axisValueLabel}<br/>推理时间: ${Math.abs(bar.value ?? 0).toFixed(3)}s`
      },
    },
    grid: { left: 60, right: 24, top: 12, bottom: 28 },
    xAxis: { type: 'category', data: labels, axisLabel: { fontWeight: 'bold' as const } },
    yAxis: { type: 'value', name: '推理时间 (s)' },
    series: [
      {
        name: '基底',
        type: 'bar',
        stack: 'waterfall',
        data: base,
        itemStyle: { color: 'transparent' },
        barMaxWidth: 60,
        emphasis: { itemStyle: { color: 'transparent' } },
      },
      {
        name: '变化量',
        type: 'bar',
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
          formatter: (params: any) => `${(params.value ?? 0).toFixed(3)}s`,
          fontSize: 11,
        },
      },
      {
        name: '累计',
        type: 'line',
        data: [t1, t2, t3].map((v, _i) => ({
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
          formatter: (params: any) => `${(params.value ?? 0).toFixed(3)}s`,
          fontSize: 11,
          color: '#00a896',
        },
      },
    ],
  }
})

// ----- 推理时间条形图 -----
const barChartOption = computed(() => {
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
.inference { padding: 0 4px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.page-title { font-size: 22px; font-weight: 600; color: #303133; margin-bottom: 4px; }
.page-desc { font-size: 14px; color: #909399; margin: 0; }

.chart-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
}

.chart {
  height: 400px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}
</style>
