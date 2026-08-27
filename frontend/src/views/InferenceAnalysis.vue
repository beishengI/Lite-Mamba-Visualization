﻿﻿﻿﻿﻿﻿
<template>
  <div class="inference" v-loading="loading">
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">07</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">推理效率</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="归一化策略推理效率分析"
            :char-stagger="30"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          GN → Dense BN → Sparse BN 三种归一化策略的推理时间 / FPS /
          显存占用对比。
        </p>
      </div>
      <div class="masthead-right">
        <TiltCard
          v-if="uiStore.enhanced"
          :tilt-max="3"
          :scale="1.005"
          :glare="true"
          class="meta-pill-tilt"
        >
          <span class="meta-pill">E001 · E002 · E016</span>
        </TiltCard>
        <span v-else class="meta-pill">E001 · E002 · E016</span>
      </div>
    </header>

    <el-alert
      v-if="error"
      type="error"
      :title="error"
      show-icon
      :closable="false"
      style="margin-bottom: var(--sp-4)"
    />

    <div v-if="!error && experiments.length > 0" class="article-sections">
      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">01</span>
          <div class="section-titles">
            <h2 class="section-title">推理时间优化路径</h2>
            <p class="section-desc">
              瀑布图展示从 GN 到 Sparse BN 的累计推理时间变化
            </p>
          </div>
        </header>
        <div class="section-body">
          <TiltCard
            v-if="uiStore.enhanced"
            :tilt-max="3"
            :scale="1.005"
            :glare="true"
            class="chart-tilt"
          >
            <div class="chart-col">
              <LazyChart :option="waterfallOption" :height="320" />
            </div>
          </TiltCard>
          <div v-else class="chart-col">
            <LazyChart :option="waterfallOption" :height="320" />
          </div>
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">02</span>
          <div class="section-titles">
            <h2 class="section-title">三项实验指标对比</h2>
            <p class="section-desc">推理时间 / FPS / 显存占用的原始数据</p>
          </div>
        </header>
        <div class="section-body">
          <el-table
            :data="tableData"
            border
            stripe
            size="small"
            style="width: 100%"
          >
            <el-table-column prop="expId" label="实验编号" width="110" />
            <el-table-column
              prop="modelName"
              label="归一化策略"
              min-width="160"
            />
            <el-table-column
              prop="inferenceTime"
              label="推理时间 (s)"
              width="130"
              :formatter="fmtNum"
            />
            <el-table-column
              prop="fps"
              label="FPS"
              width="110"
              :formatter="fmtNum"
            />
            <el-table-column
              prop="gpuMem"
              label="显存占用 (GB)"
              width="140"
              :formatter="fmtNum"
            />
          </el-table>
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">03</span>
          <div class="section-titles">
            <h2 class="section-title">效率指标条形图</h2>
            <p class="section-desc">
              按实验分组的推理时间 / FPS / 显存并行对比
            </p>
          </div>
        </header>
        <div class="section-body">
          <div class="chart-col">
            <LazyChart :option="barChartOption" :height="320" />
          </div>
        </div>
      </article>
    </div>

    <el-empty
      v-if="!loading && !error && experiments.length === 0"
      description="暂无实验数据"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import "echarts";
import { fetchExperiments } from "../api/experiments";
import { useUiStore } from "../stores/ui";
import TiltCard from "../components/primitives/TiltCard.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import LazyChart from "../components/primitives/LazyChart.vue";
import type { ExperimentWithMetric } from "../types";

const loading = ref(false);
const error = ref("");
const experiments = ref<ExperimentWithMetric[]>([]);
const uiStore = useUiStore();

onMounted(async () => {
  loading.value = true;
  error.value = "";
  try {
    experiments.value = await fetchExperiments();
  } catch (e: any) {
    error.value = e?.message || "数据加载失败，请检查后端服务是否正常运行";
    console.error("加载实验数据失败:", e);
  } finally {
    loading.value = false;
  }
});

const expMap = computed(() => {
  const map: Record<string, ExperimentWithMetric> = {};
  for (const exp of experiments.value) {
    map[exp.exp_id] = exp;
  }
  return map;
});

const e001 = computed(() => expMap.value["E001"]);
const e002 = computed(() => expMap.value["E002"]);
const e016 = computed(() => expMap.value["E016"]);

interface TableRow {
  expId: string;
  modelName: string;
  inferenceTime: number | null;
  fps: number | null;
  gpuMem: number | null;
}

const tableData = computed<TableRow[]>(() => {
  const ids = ["E001", "E002", "E016"];
  return ids.map((id) => {
    const exp = expMap.value[id];
    return {
      expId: id,
      modelName:
        exp?.model_name ??
        (id === "E001"
          ? "GN-Baseline"
          : id === "E002"
            ? "Sparse BN"
            : "Dense BN"),
      inferenceTime: exp?.metric?.inference_time_s ?? null,
      fps: exp?.metric?.fps ?? null,
      gpuMem: exp?.metric?.gpu_memory_gb ?? null,
    };
  });
});

function fmtNum(_row: any, _col: any, val: number): string {
  if (val == null || typeof val !== "number") return "-";
  return val.toFixed(4);
}

const waterfallOption = computed(() => {
  const t1 = e001.value?.metric?.inference_time_s;
  const t2 = e016.value?.metric?.inference_time_s;
  const t3 = e002.value?.metric?.inference_time_s;

  const labels = ["GN (E001)", "Dense BN (E016)", "Sparse BN (E002)"];
  const colors = ["#7A7A7A", "#A66B0E", "#2F7A3E"];

  if (
    t1 == null ||
    isNaN(t1) ||
    t2 == null ||
    isNaN(t2) ||
    t3 == null ||
    isNaN(t3)
  ) {
    return {
      title: {
        text: "数据加载中...",
        left: "center",
        top: "center",
        textStyle: { fontSize: 14, color: "#7A7A7A" },
      },
      xAxis: { type: "category", data: labels },
      yAxis: { type: "value" },
      series: [],
    };
  }

  const base: number[] = [];
  const values: number[] = [];
  const allValues = [t1, t2 - t1, t3 - t2];
  let running = 0;
  for (let i = 0; i < allValues.length; i++) {
    const delta = allValues[i];
    if (delta >= 0) {
      base.push(running);
      values.push(delta);
    } else {
      base.push(running + delta);
      values.push(-delta);
    }
    running += delta;
  }

  return {
    tooltip: {
      trigger: "axis",
      formatter: (params: any[]) => {
        const bar = params.find((p) => p.seriesName === "变化量");
        if (!bar) return "";
        return `${bar.axisValueLabel}<br/>推理时间: ${Math.abs(bar.value ?? 0).toFixed(3)}s`;
      },
    },
    grid: { left: 60, right: 24, top: 12, bottom: 28 },
    xAxis: {
      type: "category",
      data: labels,
      axisLabel: { fontWeight: "bold" as const, color: "#2E2E2E" },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
    },
    yAxis: {
      type: "value",
      name: "推理时间 (s)",
      nameTextStyle: { fontSize: 11 },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      splitLine: { lineStyle: { color: "#F3F0E9" } },
    },
    series: [
      {
        name: "基底",
        type: "bar",
        stack: "waterfall",
        data: base,
        itemStyle: { color: "transparent" },
        barMaxWidth: 60,
        emphasis: { itemStyle: { color: "transparent" } },
      },
      {
        name: "变化量",
        type: "bar",
        stack: "waterfall",
        data: values.map((v, i) => ({
          value: v,
          itemStyle: {
            color: colors[i],
            borderRadius: v >= 0 ? [2, 2, 0, 0] : [0, 0, 2, 2],
          },
        })),
        barMaxWidth: 60,
        label: {
          show: true,
          position: "top",
          formatter: (params: any) => `${(params.value ?? 0).toFixed(3)}s`,
          fontSize: 11,
          color: "#555",
        },
      },
      {
        name: "累计",
        type: "line",
        data: [t1, t2, t3].map((v) => ({
          value: v,
          symbol: "circle",
          symbolSize: 8,
        })),
        lineStyle: { type: "dashed" as const, color: "#00857A", width: 2 },
        itemStyle: { color: "#00857A" },
        smooth: false,
        showSymbol: true,
        label: {
          show: true,
          position: "bottom",
          formatter: (params: any) => `${(params.value ?? 0).toFixed(3)}s`,
          fontSize: 11,
          color: "#00857A",
        },
      },
    ],
  };
});

const barChartOption = computed(() => {
  const ids = ["E001", "E002", "E016"];
  const labels = ids.map((id) => {
    const exp = expMap.value[id];
    const name =
      id === "E001" ? "GN" : id === "E002" ? "Sparse BN" : "Dense BN";
    return `${id}\n${exp?.model_name ?? name}`;
  });

  const timeData = ids.map(
    (id) => expMap.value[id]?.metric?.inference_time_s ?? 0,
  );
  const fpsData = ids.map((id) => expMap.value[id]?.metric?.fps ?? 0);
  const memData = ids.map((id) => expMap.value[id]?.metric?.gpu_memory_gb ?? 0);

  return {
    tooltip: { trigger: "axis" as const },
    legend: {
      bottom: 0,
      data: ["推理时间 (s)", "FPS", "显存 (GB)"],
      textStyle: { fontFamily: "IBM Plex Sans", fontSize: 12, color: "#555" },
    },
    grid: { left: 55, right: 24, top: 12, bottom: 48 },
    xAxis: {
      type: "category" as const,
      data: labels,
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      axisLabel: { color: "#2E2E2E" },
    },
    yAxis: [
      {
        type: "value" as const,
        name: "推理时间 (s) / FPS",
        nameTextStyle: { fontSize: 11 },
        axisLine: { lineStyle: { color: "#E5E1D8" } },
        splitLine: { lineStyle: { color: "#F3F0E9" } },
      },
      {
        type: "value" as const,
        name: "显存 (GB)",
        nameTextStyle: { fontSize: 11 },
        splitLine: { show: false },
        axisLine: { lineStyle: { color: "#E5E1D8" } },
      },
    ],
    series: [
      {
        name: "推理时间 (s)",
        type: "bar" as const,
        data: timeData,
        itemStyle: { color: "#00857A", borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 0,
      },
      {
        name: "FPS",
        type: "bar" as const,
        data: fpsData,
        itemStyle: { color: "#2F7A3E", borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 0,
      },
      {
        name: "显存 (GB)",
        type: "bar" as const,
        data: memData,
        itemStyle: { color: "#A66B0E", borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 32,
        yAxisIndex: 1,
      },
    ],
  };
});
</script>

<style scoped>
.inference {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
}

.page-masthead {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-6);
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

.meta-pill {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--accent);
  background: var(--accent-soft);
  padding: 4px 10px;
  border-radius: var(--r-pill);
  letter-spacing: var(--ls-meta);
}

.meta-pill-tilt {
  display: inline-block;
}

.meta-pill-tilt :deep(.tilt-card) {
  display: inline-block;
}

.chart-tilt {
  display: flex;
  flex-direction: column;
}

.chart-tilt :deep(.tilt-card) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.chart-tilt :deep(.tilt-content) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.chart-tilt :deep(.chart-col) {
  flex: 1;
}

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
  min-width: 0;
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

.chart-col {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-4);
}

.chart {
  height: 380px;
}

@media (max-width: 1024px) {
  .section-body {
    padding-left: 0;
  }
  .page-masthead {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
