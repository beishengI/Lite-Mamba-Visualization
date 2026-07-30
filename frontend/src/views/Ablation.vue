<template>
  <div class="ablation">
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">04</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">消融实验</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="模块消融对比"
            :char-stagger="38"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          E005–E010 逐步累积模块的 ΔDice / ΔHD95 / ΔParams / ΔFLOPs 瀑布图分析。
        </p>
      </div>
    </header>

    <div v-loading="loading" class="content-area">
      <section class="article-sections">
        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">01</span>
            <div class="section-titles">
              <h2 class="section-title">ΔDice 累积瀑布图</h2>
              <p class="section-desc">每步模块加入带来的 Dice 增量</p>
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
              <AblationWaterfall :data="ablationData" />
            </TiltCard>
            <AblationWaterfall v-else :data="ablationData" />
          </div>
        </article>

        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">02</span>
            <div class="section-titles">
              <h2 class="section-title">模块影响矩阵</h2>
              <p class="section-desc">各模块对 Params / FLOPs 的影响</p>
            </div>
          </header>
          <div class="section-body">
            <VChart
              v-if="impactOption"
              :option="impactOption"
              autoresize
              class="impact-chart"
            />
            <el-empty v-else description="暂无数据" />
          </div>
        </article>

        <article v-reveal class="section">
          <header class="section-head">
            <span class="section-no mono">03</span>
            <div class="section-titles">
              <h2 class="section-title">消融实验完整指标</h2>
              <p class="section-desc">所有累积与增量指标的原始数据</p>
            </div>
          </header>
          <div class="section-body">
            <el-table
              :data="ablationData"
              border
              stripe
              size="small"
              style="width: 100%"
              max-height="480"
            >
              <el-table-column prop="step" label="实验" width="80" fixed />
              <el-table-column prop="label" label="模块配置" min-width="140" />
              <el-table-column
                prop="dice_avg"
                label="Dice Avg"
                width="100"
                :formatter="fmt4"
                sortable
              />
              <el-table-column
                prop="hd95_avg"
                label="HD95 Avg"
                width="100"
                :formatter="fmt2"
                sortable
              />
              <el-table-column
                prop="delta_dice_avg"
                label="ΔDice"
                width="100"
                sortable
              >
                <template #default="{ row }">
                  <span :class="deltaClass(row.delta_dice_avg)">{{
                    fmtDeltaSign(row.delta_dice_avg)
                  }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="delta_hd95_avg"
                label="ΔHD95"
                width="100"
                sortable
              >
                <template #default="{ row }">
                  <span :class="deltaClass(row.delta_hd95_avg)">{{
                    fmtDeltaSign(row.delta_hd95_avg)
                  }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="cumulative_params"
                label="Params(M)"
                width="110"
                :formatter="fmt2"
                sortable
              />
              <el-table-column
                prop="cumulative_flops"
                label="FLOPs(G)"
                width="110"
                :formatter="fmt2"
                sortable
              />
              <el-table-column
                prop="delta_params"
                label="ΔParams(M)"
                width="110"
                sortable
              >
                <template #default="{ row }">
                  <span :class="deltaClass(row.delta_params)">{{
                    fmtDeltaSign(row.delta_params)
                  }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="delta_flops"
                label="ΔFLOPs(G)"
                width="110"
                sortable
              >
                <template #default="{ row }">
                  <span :class="deltaClass(row.delta_flops)">{{
                    fmtDeltaSign(row.delta_flops)
                  }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </article>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { use } from "echarts/core";
import { BarChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import VChart from "vue-echarts";
import AblationWaterfall from "../components/charts/AblationWaterfall.vue";
import TiltCard from "../components/primitives/TiltCard.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";
import { useUiStore } from "../stores/ui";
import { fetchAblationData } from "../api/experiments";
import type { AblationResult } from "../types";

const uiStore = useUiStore();

use([
  BarChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  CanvasRenderer,
]);

const loading = ref(false);
const ablationData = ref<AblationResult[]>([]);

onMounted(async () => {
  loading.value = true;
  try {
    ablationData.value = await fetchAblationData();
  } catch (e) {
    console.error("加载消融数据失败:", e);
  } finally {
    loading.value = false;
  }
});

const impactOption = computed(() => {
  if (!ablationData.value || ablationData.value.length === 0) return null;

  const steps = ablationData.value.map((d) => d.step);
  const labels = ablationData.value.map((d) => d.label);

  return {
    tooltip: {
      trigger: "axis" as const,
      axisPointer: { type: "shadow" as const },
      formatter: (params: any[]) => {
        const idx = params[0].dataIndex;
        const d = ablationData.value[idx];
        let html = `<strong>${d.step} — ${d.label}</strong><br/>`;
        params.forEach((p: any) => {
          html += `${p.marker} ${p.seriesName}: <strong>${p.value.toFixed(4)}</strong><br/>`;
        });
        return html;
      },
    },
    legend: {
      data: ["ΔParams(M)", "ΔFLOPs(G)"],
      top: 0,
      textStyle: { fontFamily: "IBM Plex Sans", fontSize: 12 },
    },
    grid: { left: 100, right: 50, top: 40, bottom: 20 },
    xAxis: {
      type: "value" as const,
      name: "变化量",
      nameTextStyle: { fontSize: 11 },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
      splitLine: { lineStyle: { color: "#F3F0E9" } },
    },
    yAxis: {
      type: "category" as const,
      data: steps,
      axisLabel: {
        formatter: (val: string, idx: number) => `${val}  ${labels[idx]}`,
        fontSize: 11,
        color: "#2E2E2E",
      },
      axisLine: { lineStyle: { color: "#E5E1D8" } },
    },
    series: [
      {
        name: "ΔParams(M)",
        type: "bar",
        data: ablationData.value.map((d) => d.delta_params),
        itemStyle: { color: "#00857A", borderRadius: [0, 2, 2, 0] },
        label: {
          show: true,
          position: "right",
          formatter: (p: any) => `${p.value.toFixed(2)}M`,
          fontSize: 10,
          color: "#555",
        },
      },
      {
        name: "ΔFLOPs(G)",
        type: "bar",
        data: ablationData.value.map((d) => d.delta_flops),
        itemStyle: { color: "#2F7A3E", borderRadius: [0, 2, 2, 0] },
        label: {
          show: true,
          position: "right",
          formatter: (p: any) => `${p.value.toFixed(2)}G`,
          fontSize: 10,
          color: "#555",
        },
      },
    ],
  };
});

function fmt4(_r: any, _c: any, val: number): string {
  return val?.toFixed(4) ?? "-";
}
function fmt2(_r: any, _c: any, val: number): string {
  return val?.toFixed(2) ?? "-";
}
function fmtDeltaSign(val: number): string {
  return (val >= 0 ? "+" : "") + val.toFixed(4);
}
function deltaClass(val: number): string {
  if (val > 0) return "delta-up";
  if (val < 0) return "delta-down";
  return "delta-zero";
}
</script>

<style scoped>
.ablation {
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

.impact-chart {
  width: 100%;
  height: 320px;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-3);
}

.delta-up {
  color: var(--signal-pos);
  font-weight: 500;
}
.delta-down {
  color: var(--signal-neg);
  font-weight: 500;
}
.delta-zero {
  color: var(--ink-4);
}

@media (max-width: 1024px) {
  .section-body {
    padding-left: 0;
  }
}
</style>
