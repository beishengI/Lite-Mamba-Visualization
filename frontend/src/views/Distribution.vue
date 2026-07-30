﻿<template>
  <div class="distribution">
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">06</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">分布分析</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="251 例测试集指标分布"
            :char-stagger="32"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          选择实验，查看 Dice / HD95 在 TC / WT / ET
          三区域的直方图与箱线图分布。
        </p>
      </div>
      <div class="masthead-right">
        <div class="toolbar-field">
          <span class="field-label">实验</span>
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
              :label="`${exp.exp_id} — ${exp.model_name}`"
              :value="exp.exp_id"
            />
          </el-select>
        </div>
      </div>
    </header>

    <section class="article-sections">
      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">01</span>
          <div class="section-titles">
            <h2 class="section-title">Dice / HD95 分布直方图</h2>
            <p class="section-desc">20 个 bin 的频数分布</p>
          </div>
        </header>
        <div class="section-body">
          <div class="charts-row">
            <component
              :is="uiStore.enhanced ? 'div' : 'div'"
              class="chart-col-wrap"
            >
              <TiltCard
                v-if="uiStore.enhanced"
                :tilt-max="4"
                :scale="1.005"
                :glare="true"
                class="chart-tilt"
              >
                <div class="chart-col">
                  <h3 class="chart-title">Dice 分布</h3>
                  <LazyChart :option="diceHistogramOption" :height="320" />
                </div>
              </TiltCard>
              <div v-else class="chart-col">
                <h3 class="chart-title">Dice 分布</h3>
                <LazyChart :option="diceHistogramOption" :height="320" />
              </div>
            </component>
            <component
              :is="uiStore.enhanced ? 'div' : 'div'"
              class="chart-col-wrap"
            >
              <TiltCard
                v-if="uiStore.enhanced"
                :tilt-max="4"
                :scale="1.005"
                :glare="true"
                class="chart-tilt"
              >
                <div class="chart-col">
                  <h3 class="chart-title">HD95 分布</h3>
                  <LazyChart :option="hd95HistogramOption" :height="320" />
                </div>
              </TiltCard>
              <div v-else class="chart-col">
                <h3 class="chart-title">HD95 分布</h3>
                <LazyChart :option="hd95HistogramOption" :height="320" />
              </div>
            </component>
          </div>
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">02</span>
          <div class="section-titles">
            <h2 class="section-title">各区域 Dice 箱线图</h2>
            <p class="section-desc">TC / WT / ET 三区域的五数概括</p>
          </div>
        </header>
        <div class="section-body">
          <div class="chart-col full">
            <LazyChart :option="diceBoxPlotOption" :height="320" />
          </div>
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">03</span>
          <div class="section-titles">
            <h2 class="section-title">各区域 HD95 箱线图</h2>
            <p class="section-desc">TC / WT / ET 三区域的五数概括</p>
          </div>
        </header>
        <div class="section-body">
          <div class="chart-col full">
            <LazyChart :option="boxPlotOption" :height="320" />
          </div>
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">04</span>
          <div class="section-titles">
            <h2 class="section-title">小提琴图（核密度估计）</h2>
            <p class="section-desc">Dice 与 HD95 在三区域上的分布形状对比</p>
          </div>
        </header>
        <div class="section-body">
          <div class="charts-row">
            <div class="chart-col">
              <h3 class="chart-title">Dice 小提琴图</h3>
              <LazyChart :option="diceViolinOption" :height="320" />
            </div>
            <div class="chart-col">
              <h3 class="chart-title">HD95 小提琴图</h3>
              <LazyChart :option="hd95ViolinOption" :height="320" />
            </div>
          </div>
        </div>
      </article>

      <article class="section" v-if="summary.length > 0">
        <header class="section-head">
          <span class="section-no mono">05</span>
          <div class="section-titles">
            <h2 class="section-title">统计摘要</h2>
            <p class="section-desc">均值 / 标准差 / 中位数 / 极值</p>
          </div>
        </header>
        <div class="section-body">
          <StaggerReveal
            v-if="uiStore.enhanced"
            :stagger="60"
            :duration="500"
            :initial-delay="80"
            :threshold="0.1"
            tag="div"
            class="summary-cards"
            from="bottom"
          >
            <TiltCard
              v-for="card in summary"
              :key="card.title"
              :tilt-max="4"
              :scale="1.005"
              :glare="true"
              class="summary-tilt"
            >
              <MetricCard
                :title="card.title"
                :value="card.value"
                :unit="card.unit"
                :color="card.color"
                :icon="card.icon"
              />
            </TiltCard>
          </StaggerReveal>
          <div v-else class="summary-cards">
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
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import "echarts";
import { useExperimentStore } from "../stores/experiment";
import { useUiStore } from "../stores/ui";
import { fetchPerCaseMetrics } from "../api/metrics";
import type { PerCaseMetric } from "../types";
import MetricCard from "../components/common/MetricCard.vue";
import StaggerReveal from "../components/primitives/StaggerReveal.vue";
import TiltCard from "../components/primitives/TiltCard.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import LazyChart from "../components/primitives/LazyChart.vue";

const store = useExperimentStore();
const uiStore = useUiStore();
const selectedExpId = ref("E016");
const metrics = ref<PerCaseMetric[]>([]);
const loading = ref(false);

onMounted(async () => {
  await store.loadExperiments();
  if (store.experiments.some((e) => e.exp_id === "E016")) {
    selectedExpId.value = "E016";
  } else if (store.experiments.length > 0) {
    selectedExpId.value = store.experiments[0].exp_id;
  }
  await loadData();
});

async function loadData() {
  if (!selectedExpId.value) {
    metrics.value = [];
    return;
  }
  loading.value = true;
  try {
    metrics.value = await fetchPerCaseMetrics(selectedExpId.value);
  } finally {
    loading.value = false;
  }
}

function computeHistogram(values: number[], bins = 20) {
  if (values.length === 0)
    return { labels: [] as string[], counts: [] as number[] };
  const min = Math.min(...values);
  const max = Math.max(...values);
  const binWidth = (max - min) / bins;
  const counts = new Array(bins).fill(0);
  for (const v of values) {
    const idx = Math.min(Math.floor((v - min) / binWidth), bins - 1);
    counts[idx]++;
  }
  const labels = counts.map((_, i) => {
    const lo = (min + i * binWidth).toFixed(3);
    const hi = (min + (i + 1) * binWidth).toFixed(3);
    return `${lo}–${hi}`;
  });
  return { labels, counts };
}

function makeHistogramOption(_title: string, values: number[], color: string) {
  const { labels, counts } = computeHistogram(values);
  return {
    tooltip: {
      trigger: "axis" as const,
      axisPointer: { type: "shadow" as const },
    },
    grid: { left: 50, right: 16, top: 12, bottom: 50 },
    xAxis: {
      type: "category" as const,
      data: labels,
      axisLabel: { rotate: 45, fontSize: 10, interval: 1, color: "#7A7A7A" },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
    },
    yAxis: {
      type: "value" as const,
      name: "频数",
      nameTextStyle: { fontSize: 11 },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      splitLine: { lineStyle: { color: "#F3F0E9" } },
    },
    series: [
      {
        type: "bar" as const,
        data: counts,
        itemStyle: { color, borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 24,
      },
    ],
  };
}

const diceValues = computed(() =>
  metrics.value.map((m) => m.dice).filter((v) => v != null && !isNaN(v)),
);

const hd95Values = computed(() =>
  metrics.value.map((m) => m.hd95).filter((v) => v != null && !isNaN(v)),
);

const diceHistogramOption = computed(() =>
  makeHistogramOption("Dice", diceValues.value, "#00857A"),
);

const hd95HistogramOption = computed(() =>
  makeHistogramOption("HD95", hd95Values.value, "#A66B0E"),
);

type FiveNum = [number, number, number, number, number];

function fiveNumberSummary(values: number[]): FiveNum {
  const sorted = [...values].sort((a, b) => a - b);
  const len = sorted.length;
  return [
    sorted[0],
    sorted[Math.floor(len * 0.25)],
    sorted[Math.floor(len * 0.5)],
    sorted[Math.floor(len * 0.75)],
    sorted[len - 1],
  ];
}

const regionOrder = ["TC", "WT", "ET"] as const;
const regionColors: Record<string, string> = {
  TC: "#B0341E",
  WT: "#2F7A3E",
  ET: "#2856A0",
};

const boxPlotData = computed(() => {
  return regionOrder.map((region) => {
    const vals = metrics.value
      .filter((m) => m.region === region)
      .map((m) => m.hd95)
      .filter((v) => v != null && !isNaN(v));
    return vals.length > 0 ? fiveNumberSummary(vals) : [0, 0, 0, 0, 0];
  });
});

const boxPlotOption = computed(() => ({
  tooltip: { trigger: "item" as const },
  grid: { left: 60, right: 24, top: 16, bottom: 32 },
  xAxis: {
    type: "category" as const,
    data: regionOrder.map((r) => `${r} — HD95`),
    axisLine: { lineStyle: { color: "#E5E1D8" } },
    axisLabel: { color: "#2E2E2E" },
  },
  yAxis: {
    type: "value" as const,
    name: "HD95 (mm)",
    nameTextStyle: { fontSize: 11 },
    axisLine: { lineStyle: { color: "#E5E1D8" } },
    splitLine: { lineStyle: { color: "#F3F0E9" } },
  },
  series: [
    {
      type: "boxplot" as const,
      data: boxPlotData.value,
      itemStyle: {
        color: (params: { dataIndex: number }) =>
          regionColors[regionOrder[params.dataIndex]] || "#00857A",
        borderColor: (params: { dataIndex: number }) =>
          regionColors[regionOrder[params.dataIndex]] || "#00857A",
      },
      boxWidth: [20, 60],
    },
  ],
}));

// ===== Dice 箱线图 =====
const diceBoxPlotData = computed(() => {
  return regionOrder.map((region) => {
    const vals = metrics.value
      .filter((m) => m.region === region)
      .map((m) => m.dice)
      .filter((v) => v != null && !isNaN(v));
    return vals.length > 0 ? fiveNumberSummary(vals) : [0, 0, 0, 0, 0];
  });
});

const diceBoxPlotOption = computed(() => ({
  tooltip: { trigger: "item" as const },
  grid: { left: 60, right: 24, top: 16, bottom: 32 },
  xAxis: {
    type: "category" as const,
    data: regionOrder.map((r) => `${r} — Dice`),
    axisLine: { lineStyle: { color: "#E5E1D8" } },
    axisLabel: { color: "#2E2E2E" },
  },
  yAxis: {
    type: "value" as const,
    name: "Dice",
    min: 0,
    max: 1,
    nameTextStyle: { fontSize: 11 },
    axisLine: { lineStyle: { color: "#E5E1D8" } },
    splitLine: { lineStyle: { color: "#F3F0E9" } },
  },
  series: [
    {
      type: "boxplot" as const,
      data: diceBoxPlotData.value,
      itemStyle: {
        color: (params: { dataIndex: number }) =>
          regionColors[regionOrder[params.dataIndex]] || "#00857A",
        borderColor: (params: { dataIndex: number }) =>
          regionColors[regionOrder[params.dataIndex]] || "#00857A",
      },
      boxWidth: [20, 60],
    },
  ],
}));

// ===== 小提琴图（KDE） =====
interface KdePoint {
  x: number;
  density: number;
}

function computeKDE(values: number[], gridPoints = 40): KdePoint[] {
  if (values.length === 0) return [];
  const sorted = [...values].sort((a, b) => a - b);
  const min = sorted[0];
  const max = sorted[sorted.length - 1];
  const range = max - min || 1;
  // Silverman 带宽规则
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance =
    values.reduce((s, v) => s + (v - mean) ** 2, 0) / values.length;
  const sd = Math.sqrt(variance);
  const bw = sd > 0 ? 1.06 * sd * Math.pow(values.length, -0.2) : range / 10;
  const norm = 1 / (values.length * bw * Math.sqrt(2 * Math.PI));

  const points: KdePoint[] = [];
  for (let i = 0; i <= gridPoints; i++) {
    const x = min + (range * i) / gridPoints;
    let density = 0;
    for (const v of values) {
      const u = (x - v) / bw;
      density += Math.exp(-0.5 * u * u);
    }
    density *= norm;
    points.push({ x, density });
  }
  return points;
}

interface ViolinSpec {
  region: string;
  values: number[];
  color: string;
}

function makeViolinOption(
  specs: ViolinSpec[],
  metricLabel: string,
  yMin?: number,
  yMax?: number,
) {
  const validSpecs = specs.filter((s) => s.values.length > 0);
  if (validSpecs.length === 0) return {};

  const kdes = validSpecs.map((s) => ({
    region: s.region,
    color: s.color,
    values: s.values,
    kde: computeKDE(s.values),
  }));
  const maxDensity = Math.max(
    ...kdes.flatMap((k) => k.kde.map((p) => p.density)),
    0.0001,
  );

  const allValues = validSpecs.flatMap((s) => s.values);
  const globalMin = yMin ?? Math.min(...allValues);
  const globalMax = yMax ?? Math.max(...allValues);

  return {
    tooltip: {
      trigger: "item" as const,
      formatter: (params: any) => {
        const idx = params.dataIndex;
        const k = kdes[idx];
        if (!k) return "";
        const sorted = [...k.values].sort((a, b) => a - b);
        const n = sorted.length;
        const mean = k.values.reduce((a, b) => a + b, 0) / n;
        const median = sorted[Math.floor(n / 2)];
        const q1 = sorted[Math.floor(n * 0.25)];
        const q3 = sorted[Math.floor(n * 0.75)];
        return [
          `<b>${k.region}</b>`,
          `N = ${n}`,
          `Mean = ${mean.toFixed(3)}`,
          `Median = ${median.toFixed(3)}`,
          `Q1 / Q3 = ${q1.toFixed(3)} / ${q3.toFixed(3)}`,
          `Min / Max = ${sorted[0].toFixed(3)} / ${sorted[n - 1].toFixed(3)}`,
        ].join("<br/>");
      },
    },
    grid: { left: 60, right: 24, top: 16, bottom: 32 },
    xAxis: {
      type: "category" as const,
      data: validSpecs.map((k) => k.region),
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      axisLabel: { color: "#2E2E2E" },
    },
    yAxis: {
      type: "value" as const,
      name: metricLabel,
      min: globalMin,
      max: globalMax,
      nameTextStyle: { fontSize: 11 },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      splitLine: { lineStyle: { color: "#F3F0E9" } },
    },
    series: [
      {
        type: "custom" as const,
        renderItem: (_params: any, api: any) => {
          const idx = _params.dataIndex;
          const categoryIdx = api.value(0);
          const kde = kdes[idx]?.kde;
          if (!kde || kde.length === 0) return null;

          // 类别区间端点
          const catStart = api.coord([categoryIdx - 0.5, 0])[0];
          const catEnd = api.coord([categoryIdx + 0.5, 0])[0];
          const centerX = (catStart + catEnd) / 2;
          const maxHalfWidth = (catEnd - catStart) * 0.36;

          // 多边形点：右半（自上而下），再左半（自下而上）
          const points: number[][] = [];
          for (let i = 0; i < kde.length; i++) {
            const [, y] = api.coord([0, kde[i].x]);
            const halfWidth = (kde[i].density / maxDensity) * maxHalfWidth;
            points.push([centerX + halfWidth, y]);
          }
          for (let i = kde.length - 1; i >= 0; i--) {
            const [, y] = api.coord([0, kde[i].x]);
            const halfWidth = (kde[i].density / maxDensity) * maxHalfWidth;
            points.push([centerX - halfWidth, y]);
          }

          // 中位数线（横向）
          const sorted = [...kdes[idx].values].sort((a, b) => a - b);
          const median = sorted[Math.floor(sorted.length / 2)];
          const [, medianY] = api.coord([0, median]);
          const medianHalfWidth = maxHalfWidth * 0.5;

          return {
            type: "group",
            children: [
              {
                type: "polygon",
                shape: { points },
                style: {
                  fill: kdes[idx].color,
                  stroke: kdes[idx].color,
                  lineWidth: 1,
                  opacity: 0.55,
                },
              },
              {
                type: "line",
                shape: {
                  x1: centerX - medianHalfWidth,
                  y1: medianY,
                  x2: centerX + medianHalfWidth,
                  y2: medianY,
                },
                style: {
                  stroke: "#1A1A1A",
                  lineWidth: 1.5,
                },
              },
            ],
          };
        },
        data: validSpecs.map((_, i) => [i, 0]),
      },
    ],
  };
}

const diceViolinOption = computed(() => {
  const specs: ViolinSpec[] = regionOrder.map((region) => ({
    region,
    color: regionColors[region],
    values: metrics.value
      .filter((m) => m.region === region)
      .map((m) => m.dice)
      .filter((v) => v != null && !isNaN(v)),
  }));
  return makeViolinOption(specs, "Dice", 0, 1);
});

const hd95ViolinOption = computed(() => {
  const specs: ViolinSpec[] = regionOrder.map((region) => ({
    region,
    color: regionColors[region],
    values: metrics.value
      .filter((m) => m.region === region)
      .map((m) => m.hd95)
      .filter((v) => v != null && !isNaN(v)),
  }));
  return makeViolinOption(specs, "HD95 (mm)");
});

type CardInfo = {
  title: string;
  value: number | string;
  unit: string;
  color: string;
  icon: string;
};

const summary = computed<CardInfo[]>(() => {
  const allDice = diceValues.value;
  const allHd95 = hd95Values.value;
  if (allDice.length === 0) return [];
  const diceMean = allDice.reduce((a, b) => a + b, 0) / allDice.length;
  const diceStd = Math.sqrt(
    allDice.reduce((sum, v) => sum + (v - diceMean) ** 2, 0) / allDice.length,
  );
  const diceSorted = [...allDice].sort((a, b) => a - b);
  const diceMedian = diceSorted[Math.floor(diceSorted.length / 2)];
  const diceMin = diceSorted[0];
  const diceMax = diceSorted[diceSorted.length - 1];

  const hd95Mean = allHd95.reduce((a, b) => a + b, 0) / allHd95.length;
  const hd95Sorted = [...allHd95].sort((a, b) => a - b);
  const hd95Median = hd95Sorted[Math.floor(hd95Sorted.length / 2)];
  const hd95Min = hd95Sorted[0];
  const hd95Max = hd95Sorted[hd95Sorted.length - 1];

  return [
    {
      title: `Dice 均值 — ${selectedExpId.value}`,
      value: diceMean,
      unit: "",
      color: "var(--accent)",
      icon: "DataAnalysis",
    },
    {
      title: `Dice 标准差 — ${selectedExpId.value}`,
      value: diceStd,
      unit: "",
      color: "var(--ink-4)",
      icon: "DataBoard",
    },
    {
      title: `Dice 中位数 — ${selectedExpId.value}`,
      value: diceMedian,
      unit: "",
      color: "var(--signal-pos)",
      icon: "TrendCharts",
    },
    {
      title: `Dice 最小 — ${selectedExpId.value}`,
      value: diceMin,
      unit: "",
      color: "var(--signal-warn)",
      icon: "Bottom",
    },
    {
      title: `Dice 最大 — ${selectedExpId.value}`,
      value: diceMax,
      unit: "",
      color: "var(--signal-neg)",
      icon: "Top",
    },
    {
      title: `HD95 均值 — ${selectedExpId.value}`,
      value: hd95Mean,
      unit: "mm",
      color: "var(--accent)",
      icon: "DataAnalysis",
    },
    {
      title: `HD95 中位数 — ${selectedExpId.value}`,
      value: hd95Median,
      unit: "mm",
      color: "var(--signal-pos)",
      icon: "TrendCharts",
    },
    {
      title: `HD95 最小 — ${selectedExpId.value}`,
      value: hd95Min,
      unit: "mm",
      color: "var(--signal-warn)",
      icon: "Bottom",
    },
    {
      title: `HD95 最大 — ${selectedExpId.value}`,
      value: hd95Max,
      unit: "mm",
      color: "var(--signal-neg)",
      icon: "Top",
    },
  ];
});
</script>

<style scoped>
.distribution {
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

.toolbar-field {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.field-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--ink-4);
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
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

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-4);
}

.chart-col {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-4);
}

.chart-col.full {
  padding: var(--sp-4);
}

.chart-col-wrap {
  display: flex;
  flex-direction: column;
}

.chart-tilt {
  flex: 1;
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

.summary-tilt {
  display: flex;
  flex-direction: column;
}

.summary-tilt :deep(.tilt-card) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.chart-title {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-2);
  letter-spacing: var(--ls-meta);
  margin-bottom: var(--sp-3);
  padding-bottom: var(--sp-2);
  border-bottom: 1px solid var(--rule);
}

.chart {
  height: 320px;
}

.summary-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--sp-3);
}

@media (max-width: 1024px) {
  .charts-row {
    grid-template-columns: 1fr;
  }
  .section-body {
    padding-left: 0;
  }
  .page-masthead {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
