<template>
  <div class="ablation">
    <h2 class="page-title">消融实验对比视图</h2>
    <p class="page-desc">E005–E010 模块消融实验的 ΔDice / ΔHD95 瀑布图分析</p>

    <div v-loading="loading" class="content-area">
      <!-- 瀑布图 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">ΔDice 累积瀑布图</span>
        </template>
        <AblationWaterfall :data="ablationData" />
      </el-card>

      <!-- 模块影响矩阵 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">模块影响矩阵</span>
        </template>
        <p class="section-desc">各模块对 Params / FLOPs 的影响</p>
        <VChart
          v-if="impactOption"
          :option="impactOption"
          autoresize
          class="impact-chart"
        />
        <el-empty v-else description="暂无数据" />
      </el-card>

      <!-- 原始数据表 -->
      <el-card class="section-card" shadow="never">
        <template #header>
          <span class="card-title">消融实验完整指标</span>
        </template>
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
          <el-table-column prop="dice_avg" label="Dice Avg" width="100" :formatter="fmt4" sortable />
          <el-table-column prop="hd95_avg" label="HD95 Avg" width="100" :formatter="fmt2" sortable />
          <el-table-column prop="delta_dice_avg" label="ΔDice" width="100" :formatter="fmtDelta" sortable>
            <template #default="{ row }">
              <span :class="deltaClass(row.delta_dice_avg)">{{ fmtDeltaSign(row.delta_dice_avg) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="delta_hd95_avg" label="ΔHD95" width="100" :formatter="fmtDelta" sortable>
            <template #default="{ row }">
              <span :class="deltaClass(row.delta_hd95_avg)">{{ fmtDeltaSign(row.delta_hd95_avg) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="cumulative_params" label="Params(M)" width="110" :formatter="fmt2" sortable />
          <el-table-column prop="cumulative_flops" label="FLOPs(G)" width="110" :formatter="fmt2" sortable />
          <el-table-column prop="delta_params" label="ΔParams(M)" width="110" :formatter="fmtDelta" sortable>
            <template #default="{ row }">
              <span :class="deltaClass(row.delta_params)">{{ fmtDeltaSign(row.delta_params) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="delta_flops" label="ΔFLOPs(G)" width="110" :formatter="fmtDelta" sortable>
            <template #default="{ row }">
              <span :class="deltaClass(row.delta_flops)">{{ fmtDeltaSign(row.delta_flops) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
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
import { fetchAblationData } from "../api/experiments";
import type { AblationResult } from "../types";

use([BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);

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

// 模块影响矩阵 - 水平条形图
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
        let html = `<strong>${d.step} - ${d.label}</strong><br/>`;
        params.forEach((p: any) => {
          html += `${p.marker} ${p.seriesName}: <strong>${p.value.toFixed(4)}</strong><br/>`;
        });
        return html;
      },
    },
    legend: {
      data: ["ΔParams(M)", "ΔFLOPs(G)"],
      top: 0,
    },
    grid: {
      left: 80,
      right: 40,
      top: 40,
      bottom: 20,
    },
    xAxis: {
      type: "value" as const,
      name: "变化量",
      nameTextStyle: { fontSize: 11 },
    },
    yAxis: {
      type: "category" as const,
      data: steps,
      axisLabel: {
        formatter: (val: string, idx: number) => `${val} - ${labels[idx]}`,
        fontSize: 11,
      },
    },
    series: [
      {
        name: "ΔParams(M)",
        type: "bar",
        data: ablationData.value.map((d) => d.delta_params),
        itemStyle: {
          color: "#00a896",
          borderRadius: [0, 3, 3, 0],
        },
        label: {
          show: true,
          position: "right",
          formatter: (p: any) => `${p.value.toFixed(2)}M`,
          fontSize: 10,
        },
      },
      {
        name: "ΔFLOPs(G)",
        type: "bar",
        data: ablationData.value.map((d) => d.delta_flops),
        itemStyle: {
          color: "#67c23a",
          borderRadius: [0, 3, 3, 0],
        },
        label: {
          show: true,
          position: "right",
          formatter: (p: any) => `${p.value.toFixed(2)}G`,
          fontSize: 10,
        },
      },
    ],
  };
});

// 表格格式化
function fmt4(_r: any, _c: any, val: number): string {
  return val?.toFixed(4) ?? "-";
}
function fmt2(_r: any, _c: any, val: number): string {
  return val?.toFixed(2) ?? "-";
}
function fmtDelta(_r: any, _c: any, val: number): string {
  if (val == null) return "-";
  return (val >= 0 ? "+" : "") + val.toFixed(4);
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
  padding: 0 4px;
}
.page-title {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}
.page-desc {
  font-size: 14px;
  color: #909399;
  margin-bottom: 20px;
}
.section-card {
  margin-bottom: 20px;
  border-radius: 8px;
}
.section-desc {
  font-size: 13px;
  color: #909399;
  margin-bottom: 12px;
}
.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}
.impact-chart {
  width: 100%;
  height: 300px;
}
.delta-up {
  color: #f56c6c;
  font-weight: 500;
}
.delta-down {
  color: #67c23a;
  font-weight: 500;
}
.delta-zero {
  color: #909399;
}
</style>
