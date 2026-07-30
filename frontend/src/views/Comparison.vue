<template>
  <div class="comparison">
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">05</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">模型对比</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="主流模型多维度对比"
            :char-stagger="36"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          按指标轴自由组合散点图，叠加雷达图与原始数据表，全面评估各模型。
        </p>
      </div>
    </header>

    <div v-loading="store.loading" class="content-area">
      <section class="article-sections">
        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">01</span>
            <div class="section-titles">
              <h2 class="section-title">选择对比实验</h2>
              <p class="section-desc">从全部实验中勾选需要对比的项</p>
            </div>
          </header>
          <div class="section-body">
            <ExperimentSelector />
          </div>
        </article>

        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">02</span>
            <div class="section-titles">
              <h2 class="section-title">散点分析</h2>
              <p class="section-desc">在任意两个指标维度上对比实验</p>
            </div>
            <div class="axis-selectors">
              <el-select
                v-model="scatterX"
                size="small"
                style="width: 130px"
                @change="loadScatter"
              >
                <el-option label="Dice Avg" value="dice_avg" />
                <el-option label="HD95 Avg" value="hd95_avg" />
                <el-option label="Params(M)" value="params_m" />
                <el-option label="FLOPs(G)" value="flops_g" />
                <el-option label="Time(s)" value="inference_time_s" />
                <el-option label="FPS" value="fps" />
              </el-select>
              <span class="axis-vs">vs</span>
              <el-select
                v-model="scatterY"
                size="small"
                style="width: 130px"
                @change="loadScatter"
              >
                <el-option label="Dice Avg" value="dice_avg" />
                <el-option label="HD95 Avg" value="hd95_avg" />
                <el-option label="Params(M)" value="params_m" />
                <el-option label="FLOPs(G)" value="flops_g" />
                <el-option label="Time(s)" value="inference_time_s" />
                <el-option label="FPS" value="fps" />
              </el-select>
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
              <ScatterPlot
                :data="scatterData"
                :x-label="axisLabel(scatterX)"
                :y-label="axisLabel(scatterY)"
              />
            </TiltCard>
            <ScatterPlot
              v-else
              :data="scatterData"
              :x-label="axisLabel(scatterX)"
              :y-label="axisLabel(scatterY)"
            />
          </div>
        </article>

        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">03</span>
            <div class="section-titles">
              <h2 class="section-title">多维度能力雷达</h2>
              <p class="section-desc">归一化后并排比较所选实验的综合能力</p>
            </div>
          </header>
          <div class="section-body">
            <RadarChart :data="radarData" />
          </div>
        </article>

        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">04</span>
            <div class="section-titles">
              <h2 class="section-title">全量数据对比表</h2>
              <p class="section-desc">所选实验的完整指标明细</p>
            </div>
          </header>
          <div class="section-body">
            <MetricsTable
              :experiments="store.selectedExperiments"
              :loading="store.loading"
            />
          </div>
        </article>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from "vue";
import { useExperimentStore } from "../stores/experiment";
import { useUiStore } from "../stores/ui";
import ExperimentSelector from "../components/common/ExperimentSelector.vue";
import ScatterPlot from "../components/charts/ScatterPlot.vue";
import RadarChart from "../components/charts/RadarChart.vue";
import MetricsTable from "../components/charts/MetricsTable.vue";
import TiltCard from "../components/primitives/TiltCard.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import { fetchScatterData, fetchRadarData } from "../api/experiments";
import type { ScatterPoint, RadarData } from "../types";

const store = useExperimentStore();
const uiStore = useUiStore();

const scatterX = ref("dice_avg");
const scatterY = ref("params_m");
const scatterData = ref<ScatterPoint[]>([]);
const radarData = ref<RadarData[]>([]);

const AXIS_LABELS: Record<string, string> = {
  dice_avg: "Dice Avg",
  hd95_avg: "HD95 Avg",
  params_m: "Params(M)",
  flops_g: "FLOPs(G)",
  inference_time_s: "Time(s)",
  fps: "FPS",
};

function axisLabel(val: string): string {
  return AXIS_LABELS[val] || val;
}

async function loadScatter() {
  try {
    scatterData.value = await fetchScatterData(scatterX.value, scatterY.value);
  } catch (e) {
    console.error("加载散点数据失败:", e);
  }
}

async function loadRadar(ids: string[]) {
  if (ids.length === 0) {
    radarData.value = [];
    return;
  }
  try {
    radarData.value = await fetchRadarData(ids);
  } catch (e) {
    console.error("加载雷达数据失败:", e);
  }
}

watch(
  () => store.selectedIds,
  (ids) => {
    loadRadar(ids);
  },
);

onMounted(async () => {
  await store.loadExperiments();
  await loadScatter();
  if (store.selectedIds.length > 0) {
    await loadRadar(store.selectedIds);
  }
});
</script>

<style scoped>
.comparison {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
}

.page-masthead {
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
  flex-wrap: wrap;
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
  min-width: 200px;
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

.axis-selectors {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-left: auto;
}

.axis-vs {
  font-family: var(--font-display);
  font-style: italic;
  font-size: var(--fs-meta);
  color: var(--ink-4);
}

@media (max-width: 1024px) {
  .section-body {
    padding-left: 0;
  }
  .axis-selectors {
    margin-left: 0;
  }
}
</style>
