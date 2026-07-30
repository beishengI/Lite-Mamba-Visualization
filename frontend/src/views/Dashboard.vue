<template>
  <div class="dashboard">
    <!-- 期刊式页头 -->
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">01</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">实验总览</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="Lite-Mamba 实验综合分析"
            :char-stagger="32"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          16 项实验在 BraTS-2023-GLI 测试集上的 Dice / HD95 / 复杂度 /
          推理效率综合评估。
        </p>
      </div>
      <div class="masthead-right">
        <div class="masthead-stat">
          <span class="stat-label">已加载实验</span>
          <span class="stat-value mono">{{ store.experiments.length }}</span>
        </div>
      </div>
    </header>

    <!-- 摘要统计卡片（期刊式四栏） -->
    <StaggerReveal
      v-if="summaryCards.length > 0"
      :stagger="80"
      :duration="600"
      :initial-delay="100"
      :threshold="0.1"
      :enabled="uiStore.enhanced"
      class="summary-grid"
      from="bottom"
    >
      <MetricCard
        v-for="card in summaryCards"
        :key="card.title"
        :title="card.title"
        :value="card.value"
        :unit="card.unit"
        :color="card.color"
        :icon="card.icon"
      />
    </StaggerReveal>
    <section v-else-if="summaryCards.length > 0" class="summary-grid">
      <MetricCard
        v-for="card in summaryCards"
        :key="card.title"
        :title="card.title"
        :value="card.value"
        :unit="card.unit"
        :color="card.color"
        :icon="card.icon"
      />
    </section>

    <!-- 肿瘤区域图例（行内排版，不是孤立的彩色卡） -->
    <aside class="region-legend">
      <span class="legend-eyebrow">肿瘤区域标记</span>
      <span class="legend-item">
        <span
          class="legend-dot"
          :style="{ background: 'var(--region-ncr)' }"
        ></span>
        NCR/NET <span class="legend-tag mono">label&nbsp;1</span>
      </span>
      <span class="legend-item">
        <span
          class="legend-dot"
          :style="{ background: 'var(--region-edema)' }"
        ></span>
        Edema <span class="legend-tag mono">label&nbsp;2</span>
      </span>
      <span class="legend-item">
        <span
          class="legend-dot"
          :style="{ background: 'var(--region-et)' }"
        ></span>
        ET <span class="legend-tag mono">label&nbsp;3</span>
      </span>
      <span class="legend-divider"></span>
      <span class="legend-formula"><span class="mono">TC</span> = 1+3</span>
      <span class="legend-formula"><span class="mono">WT</span> = 1+2+3</span>
      <span class="legend-formula"><span class="mono">ET</span> = 3</span>
    </aside>

    <!-- 章节列表（编辑式分隔，非卡片堆叠） -->
    <section class="article-sections">
      <!-- Section 1: 综合对比表 -->
      <article v-reveal class="section">
        <header
          class="section-head"
          @click="expandedSections.table = !expandedSections.table"
        >
          <span class="section-no mono">01</span>
          <div class="section-titles">
            <h2 class="section-title">实验指标综合对比</h2>
            <p class="section-desc">
              按分组查看 16 项实验的 Dice / HD95 / 复杂度 / 推理效率
            </p>
          </div>
          <el-icon
            class="section-toggle"
            :class="{ rotated: expandedSections.table }"
            ><ArrowDown
          /></el-icon>
        </header>
        <el-collapse-transition>
          <div v-show="expandedSections.table" class="section-body">
            <el-tabs
              v-model="activeTab"
              class="group-tabs"
              @tab-change="handleTabChange"
            >
              <el-tab-pane label="全部" name="all" />
              <el-tab-pane label="基线模型" name="baseline" />
              <el-tab-pane label="宽度消融" name="width" />
              <el-tab-pane label="模块消融" name="ablation" />
              <el-tab-pane label="SOTA对比" name="comparison" />
              <el-tab-pane label="最终模型" name="final" />
            </el-tabs>
            <MetricsTable
              :experiments="displayExperiments"
              :loading="store.loading"
            />
          </div>
        </el-collapse-transition>
      </article>

      <!-- Section 2: 消融分析 -->
      <article v-reveal class="section">
        <header
          class="section-head"
          @click="expandedSections.ablation = !expandedSections.ablation"
        >
          <span class="section-no mono">02</span>
          <div class="section-titles">
            <h2 class="section-title">消融实验分析</h2>
            <p class="section-desc">
              E005–E010，MAS → HLMCB → SE → AGD → Selective Mamba 逐步累积
            </p>
          </div>
          <el-icon
            class="section-toggle"
            :class="{ rotated: expandedSections.ablation }"
            ><ArrowDown
          /></el-icon>
        </header>
        <el-collapse-transition>
          <div v-show="expandedSections.ablation" class="section-body">
            <AblationWaterfall :data="ablationData" />
          </div>
        </el-collapse-transition>
      </article>

      <!-- Section 3: 模型对比 -->
      <article v-reveal class="section">
        <header
          class="section-head"
          @click="expandedSections.comparison = !expandedSections.comparison"
        >
          <span class="section-no mono">03</span>
          <div class="section-titles">
            <h2 class="section-title">Dice / HD95 分组对比</h2>
            <p class="section-desc">按 TC / WT / ET 三区域并行对比各实验表现</p>
          </div>
          <el-icon
            class="section-toggle"
            :class="{ rotated: expandedSections.comparison }"
            ><ArrowDown
          /></el-icon>
        </header>
        <el-collapse-transition>
          <div v-show="expandedSections.comparison" class="section-body">
            <div class="charts-row">
              <div class="chart-col">
                <h3 class="chart-title">Dice Score</h3>
                <DiceBarChart :experiments="displayExperiments" />
              </div>
              <div class="chart-col">
                <h3 class="chart-title">HD95</h3>
                <HD95BarChart :experiments="displayExperiments" />
              </div>
            </div>
          </div>
        </el-collapse-transition>
      </article>

      <!-- Section 4: 推理效率 -->
      <article v-reveal class="section">
        <header
          class="section-head"
          @click="expandedSections.inference = !expandedSections.inference"
        >
          <span class="section-no mono">04</span>
          <div class="section-titles">
            <h2 class="section-title">推理效率分析</h2>
            <p class="section-desc">
              GN → Dense BN → Sparse BN 归一化策略推理时间优化路径
            </p>
          </div>
          <el-icon
            class="section-toggle"
            :class="{ rotated: expandedSections.inference }"
            ><ArrowDown
          /></el-icon>
        </header>
        <el-collapse-transition>
          <div v-show="expandedSections.inference" class="section-body">
            <div class="charts-row">
              <div class="chart-col">
                <h3 class="chart-title">推理时间优化路径</h3>
                <LazyChart :option="inferenceWaterfallOption" :height="320" />
              </div>
              <div class="chart-col">
                <h3 class="chart-title">效率指标条形图</h3>
                <LazyChart :option="inferenceBarOption" :height="320" />
              </div>
            </div>
          </div>
        </el-collapse-transition>
      </article>

      <!-- Section 5: 病例切片 -->
      <article v-reveal class="section">
        <header
          class="section-head"
          @click="expandedSections.viewer = !expandedSections.viewer"
        >
          <span class="section-no mono">05</span>
          <div class="section-titles">
            <h2 class="section-title">病例切片查看</h2>
            <p class="section-desc">
              选择病例与实验，三视图滚轮浏览 MRI 影像与分割叠加
            </p>
          </div>
          <el-icon
            class="section-toggle"
            :class="{ rotated: expandedSections.viewer }"
            ><ArrowDown
          /></el-icon>
        </header>
        <el-collapse-transition>
          <div v-if="expandedSections.viewer" class="section-body">
            <div class="viewer-toolbar">
              <div class="toolbar-field">
                <span class="field-label">病例</span>
                <el-select
                  v-model="selectedCase"
                  placeholder="选择病例"
                  size="small"
                  style="width: 220px"
                  @change="onCaseChange"
                >
                  <el-option
                    v-for="c in cases"
                    :key="c.case_id"
                    :label="c.case_id"
                    :value="c"
                  />
                </el-select>
              </div>
              <div class="toolbar-field">
                <span class="field-label">实验</span>
                <el-select
                  v-model="selectedExpId"
                  placeholder="选择实验"
                  size="small"
                  style="width: 200px"
                >
                  <el-option
                    v-for="exp in store.experiments"
                    :key="exp.exp_id"
                    :label="`${exp.exp_id} ${exp.model_name}`"
                    :value="exp.exp_id"
                  />
                </el-select>
              </div>
              <div class="toolbar-field">
                <span class="field-label">视图</span>
                <el-radio-group v-model="displayMode" size="small">
                  <el-radio-button value="all">三视图</el-radio-button>
                  <el-radio-button value="axial">横断</el-radio-button>
                  <el-radio-button value="sagittal">矢状</el-radio-button>
                  <el-radio-button value="coronal">冠状</el-radio-button>
                </el-radio-group>
              </div>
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
            <OverlayControl
              v-model="overlayOpacity"
              v-model:showPrediction="showPrediction"
              v-model:modality="selectedModality"
            />
          </div>
        </el-collapse-transition>
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import "echarts";
import { ArrowDown } from "@element-plus/icons-vue";
import { useExperimentStore } from "../stores/experiment";
import { useUiStore } from "../stores/ui";
import type { ExperimentWithMetric, AblationResult, Case } from "../types";
import MetricCard from "../components/common/MetricCard.vue";
import StaggerReveal from "../components/primitives/StaggerReveal.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import LazyChart from "../components/primitives/LazyChart.vue";
import MetricsTable from "../components/charts/MetricsTable.vue";
import DiceBarChart from "../components/charts/DiceBarChart.vue";
import HD95BarChart from "../components/charts/HD95BarChart.vue";
import AblationWaterfall from "../components/charts/AblationWaterfall.vue";
import SliceViewer from "../components/viewer/SliceViewer.vue";
import OverlayControl from "../components/viewer/OverlayControl.vue";
import { fetchAblationData } from "../api/experiments";
import { fetchCases } from "../api/cases";

const store = useExperimentStore();
const uiStore = useUiStore();
const activeTab = ref("all");

const ablationData = ref<AblationResult[]>([]);

const cases = ref<Case[]>([]);
const selectedCase = ref<Case | null>(null);
const selectedExpId = ref("");
const sliceAxial = ref(64);
const sliceSagittal = ref(64);
const sliceCoronal = ref(64);
const overlayOpacity = ref(0.5);
const showPrediction = ref(true);
const selectedModality = ref("t1c");
const displayMode = ref<"all" | "axial" | "sagittal" | "coronal">("all");

const expandedSections = ref({
  table: true,
  ablation: true,
  comparison: true,
  inference: true,
  viewer: true,
});

onMounted(async () => {
  await store.loadExperiments();
  if (!selectedExpId.value && store.experiments.length > 0) {
    selectedExpId.value = store.experiments[0].exp_id;
  }
  loadAblationData();
  await loadCases();
});

function handleTabChange(tabName: string) {
  if (tabName === "all") {
    store.loadExperiments();
  } else {
    store.loadExperiments(tabName);
  }
}

const displayExperiments = computed(() => {
  if (activeTab.value === "all") return store.experiments;
  return store.experiments.filter(
    (e: ExperimentWithMetric) => e.exp_group === activeTab.value,
  );
});

type CardInfo = {
  title: string;
  value: number | string;
  unit: string;
  color: string;
  icon: string;
};

const summaryCards = computed<CardInfo[]>(() => {
  const all = store.experiments;
  if (all.length === 0) return [];

  const cards: CardInfo[] = [];

  const bestDice = all.reduce(
    (best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
      (curr.metric?.dice_avg ?? 0) > (best.metric?.dice_avg ?? 0) ? curr : best,
  );
  cards.push({
    title: `最佳 Dice — ${bestDice.exp_id} ${bestDice.model_name}`,
    value: bestDice.metric?.dice_avg ?? 0,
    unit: "",
    color: "var(--signal-pos)",
    icon: "Top",
  });

  const smallestParams = all.reduce(
    (best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
      (curr.metric?.params_m ?? Infinity) < (best.metric?.params_m ?? Infinity)
        ? curr
        : best,
  );
  cards.push({
    title: `最少参数量 — ${smallestParams.exp_id} ${smallestParams.model_name}`,
    value: smallestParams.metric?.params_m ?? 0,
    unit: "M",
    color: "var(--accent)",
    icon: "Coin",
  });

  const fastest = all.reduce(
    (best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
      (curr.metric?.fps ?? 0) > (best.metric?.fps ?? 0) ? curr : best,
  );
  cards.push({
    title: `最快推理 — ${fastest.exp_id} ${fastest.model_name}`,
    value: fastest.metric?.fps ?? 0,
    unit: "FPS",
    color: "var(--signal-warn)",
    icon: "Lightning",
  });

  const bestHD95 = all.reduce(
    (best: ExperimentWithMetric, curr: ExperimentWithMetric) =>
      (curr.metric?.hd95_avg ?? Infinity) < (best.metric?.hd95_avg ?? Infinity)
        ? curr
        : best,
  );
  cards.push({
    title: `最佳 HD95 — ${bestHD95.exp_id} ${bestHD95.model_name}`,
    value: bestHD95.metric?.hd95_avg ?? 0,
    unit: "",
    color: "var(--signal-neg)",
    icon: "Aim",
  });

  return cards;
});

async function loadAblationData() {
  try {
    ablationData.value = await fetchAblationData();
  } catch (e) {
    console.error("加载消融数据失败:", e);
  }
}

async function loadCases() {
  try {
    const res = await fetchCases("test", 1, 20);
    cases.value = res.items;
    if (res.items.length > 0 && !selectedCase.value) {
      selectedCase.value = res.items[0];
    }
  } catch (e) {
    console.error("加载病例列表失败:", e);
  }
}

function onCaseChange(c: Case) {
  selectedCase.value = c;
  sliceAxial.value = 64;
  sliceSagittal.value = 64;
  sliceCoronal.value = 64;
}

const expMap = computed(() => {
  const map: Record<string, ExperimentWithMetric> = {};
  for (const exp of store.experiments) {
    map[exp.exp_id] = exp;
  }
  return map;
});

const inferenceWaterfallOption = computed(() => {
  const e001 = expMap.value["E001"];
  const e002 = expMap.value["E002"];
  const e016 = expMap.value["E016"];
  const t1 = e001?.metric?.inference_time_s;
  const t2 = e016?.metric?.inference_time_s;
  const t3 = e002?.metric?.inference_time_s;
  const labels = ["GN (E001)", "Dense BN (E016)", "Sparse BN (E002)"];
  const colors = ["#7A7A7A", "var(--signal-warn)", "var(--signal-pos)"];
  if (t1 == null || t2 == null || t3 == null) {
    return {
      title: {
        text: "数据加载中...",
        left: "center",
        top: "center",
        textStyle: { fontSize: 14, color: "#7A7A7A" },
      },
      xAxis: { type: "category" as const, data: labels },
      yAxis: { type: "value" as const },
      series: [] as never[],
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
      trigger: "axis" as const,
      formatter: (params: any[]) => {
        const bar = params.find((p) => p.seriesName === "变化量");
        if (!bar) return "";
        return `${bar.axisValueLabel}<br/>推理时间: ${Math.abs(bar.value ?? 0).toFixed(3)}s`;
      },
    },
    grid: { left: 60, right: 24, top: 12, bottom: 28 },
    xAxis: {
      type: "category" as const,
      data: labels,
      axisLabel: { fontWeight: "bold" as const },
    },
    yAxis: { type: "value" as const, name: "推理时间 (s)" },
    series: [
      {
        name: "基底",
        type: "bar" as const,
        stack: "waterfall",
        data: base,
        itemStyle: { color: "transparent" },
        barMaxWidth: 60,
        emphasis: { itemStyle: { color: "transparent" } },
      },
      {
        name: "变化量",
        type: "bar" as const,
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
          formatter: (p: any) => `${Math.abs(p.value).toFixed(3)}s`,
          fontSize: 11,
        },
      },
      {
        name: "累计",
        type: "line" as const,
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
          formatter: (p: any) => `${p.value.toFixed(3)}s`,
          fontSize: 11,
          color: "#00857A",
        },
      },
    ],
  };
});

const inferenceBarOption = computed(() => {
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
    legend: { bottom: 0, data: ["推理时间 (s)", "FPS", "显存 (GB)"] },
    grid: { left: 55, right: 24, top: 12, bottom: 48 },
    xAxis: { type: "category" as const, data: labels },
    yAxis: [
      { type: "value" as const, name: "推理时间 (s) / FPS" },
      { type: "value" as const, name: "显存 (GB)", splitLine: { show: false } },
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
.dashboard {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
}

/* ============================================================
   页头（期刊式）
   ============================================================ */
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

.eyebrow-label {
  color: var(--ink-3);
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

.masthead-right {
  flex-shrink: 0;
  border-left: 1px solid var(--rule);
  padding-left: var(--sp-5);
}

.masthead-stat {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.stat-label {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
  text-transform: uppercase;
}

.stat-value {
  font-family: var(--font-mono);
  font-size: 24px;
  font-weight: 500;
  color: var(--ink-1);
  line-height: 1;
}

/* ============================================================
   摘要卡网格
   ============================================================ */
.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--sp-3);
}

/* ============================================================
   区域图例（行内排版）
   ============================================================ */
.region-legend {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.legend-eyebrow {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--ink-4);
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  margin-right: var(--sp-2);
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  color: var(--ink-2);
}

.legend-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: var(--r-pill);
}

.legend-tag {
  font-size: var(--fs-micro);
  color: var(--ink-4);
  background: var(--paper-soft);
  padding: 1px 6px;
  border-radius: var(--r-subtle);
}

.legend-divider {
  width: 1px;
  height: 14px;
  background: var(--rule-strong);
  margin: 0 var(--sp-1);
}

.legend-formula {
  color: var(--ink-3);
}

.legend-formula .mono {
  color: var(--ink-1);
  font-weight: 600;
  margin-right: 4px;
}

/* ============================================================
   章节列表
   ============================================================ */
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
  cursor: pointer;
  user-select: none;
  padding: var(--sp-2) 0;
  transition: opacity var(--t-fast);
}

.section-head:hover {
  opacity: 0.7;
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

.section-toggle {
  color: var(--ink-4);
  font-size: 14px;
  transition: transform var(--t-med);
  flex-shrink: 0;
  margin-top: 6px;
}

.section-toggle.rotated {
  transform: rotate(180deg);
}

.section-body {
  padding: var(--sp-4) 0 0 calc(32px + var(--sp-4));
}

/* ============================================================
   章节内部
   ============================================================ */
.group-tabs {
  margin-bottom: var(--sp-3);
}

.group-tabs :deep(.el-tabs__header) {
  margin-bottom: var(--sp-3);
}

.group-tabs :deep(.el-tabs__item) {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--ink-3);
}

.group-tabs :deep(.el-tabs__item.is-active) {
  color: var(--accent);
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-4);
}

.chart-col {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  /* border 与 padding 由内部图表组件提供，避免前后双框 */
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
  height: 340px;
}

/* ============================================================
   病例切片查看器
   ============================================================ */
.viewer-toolbar {
  display: flex;
  align-items: center;
  gap: var(--sp-5);
  flex-wrap: wrap;
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  margin-bottom: var(--sp-3);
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

.viewer-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-3);
  margin-bottom: var(--sp-3);
}

.viewer-grid.single {
  grid-template-columns: 1fr;
}

/* ============================================================
   响应式
   ============================================================ */
@media (max-width: 1024px) {
  .charts-row {
    grid-template-columns: 1fr;
  }
  .viewer-grid {
    grid-template-columns: 1fr;
  }
  .section-body {
    padding-left: 0;
  }
}

@media (max-width: 640px) {
  .page-masthead {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--sp-3);
  }
  .masthead-right {
    border-left: none;
    padding-left: 0;
    border-top: 1px solid var(--rule);
    padding-top: var(--sp-3);
    width: 100%;
  }
  .masthead-stat {
    align-items: flex-start;
  }
  .page-title {
    font-size: 24px;
  }
}
</style>
