<template>
  <div class="radar-container">
    <VChart
      v-if="chartOption"
      :option="chartOption"
      autoresize
      class="chart-instance"
    />
    <el-empty v-else description="暂无雷达数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { RadarChart } from "echarts/charts";
import {
  TooltipComponent,
  LegendComponent,
  RadarComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import VChart from "vue-echarts";
import type { RadarData } from "../../types";

use([RadarChart, TooltipComponent, LegendComponent, RadarComponent, CanvasRenderer]);

const props = defineProps<{
  data: RadarData[];
}>();

const COLOR_PALETTE = [
  "#00a896", "#67c23a", "#e6a23c", "#f56c6c",
  "#909399", "#9b59b6", "#1abc9c", "#e74c3c",
  "#3498db", "#2ecc71", "#f39c12", "#8e44ad",
];

const DIMENSION_LABELS: Record<string, string> = {
  Dice: "Dice (\u2191)",
  HD95: "HD95 (\u2193)",
  Params: "Params(M) (\u2193)",
  FLOPs: "FLOPs(G) (\u2193)",
  Speed: "Speed(FPS) (\u2191)",
};

// 各维度理想方向用于归一化: true = 越大越好, false = 越小越好
const DIMENSION_DIRECTION: Record<string, boolean> = {
  Dice: true,
  HD95: false,
  Params: false,
  FLOPs: false,
  Speed: true,
};

const chartOption = computed(() => {
  if (!props.data || props.data.length === 0) return null;

  // 收集所有维度名称
  const dimNames =
    props.data[0]?.dimensions.map((d) => d.name) || [];

  // 为每个维度计算全局 min/max，用于归一化(0-100)
  const dimMinMax: Record<string, { min: number; max: number }> = {};
  for (const name of dimNames) {
    const values = props.data
      .flatMap((d) => d.dimensions)
      .filter((dim) => dim.name === name)
      .map((dim) => dim.value);
    dimMinMax[name] = {
      min: Math.min(...values),
      max: Math.max(...values),
    };
  }

  // 归一化到 0-100，考虑方向
  function normalize(name: string, value: number): number {
    const { min, max } = dimMinMax[name];
    const range = max - min || 1;
    const direction = DIMENSION_DIRECTION[name];
    // 越大越好: 归一化到 0-100
    // 越小越好: 归一化到 100-0 (反向)
    const normalized = ((value - min) / range) * 100;
    return direction ? normalized : 100 - normalized;
  }

  const indicator = dimNames.map((name) => ({
    name: DIMENSION_LABELS[name] || name,
    max: 100,
  }));

  const series = [
    {
      type: "radar" as const,
      data: props.data.map((d, i) => ({
        name: `${d.exp_id} - ${d.model_name}`,
        value: d.dimensions.map((dim) =>
          normalize(dim.name, dim.value)
        ),
        lineStyle: {
          color: COLOR_PALETTE[i % COLOR_PALETTE.length],
        },
        areaStyle: {
          color: COLOR_PALETTE[i % COLOR_PALETTE.length],
          opacity: 0.1,
        },
      })),
      symbol: "circle",
      symbolSize: 6,
      label: {
        show: true,
        formatter: (_p: any) => "",
      },
    },
  ];

  return {
    tooltip: {
      trigger: "item" as const,
      formatter: (params: any) => {
        const d = params.data;
        if (!d) return "";
        const radarData = props.data.find(
          (r) => `${r.exp_id} - ${r.model_name}` === d.name
        );
        if (!radarData) return d.name;

        let html = `<strong>${radarData.exp_id} - ${radarData.model_name}</strong><br/>`;
        radarData.dimensions.forEach((dim) => {
          html += `${DIMENSION_LABELS[dim.name] || dim.name}: <strong>${dim.value.toFixed(4)}</strong><br/>`;
        });
        return html;
      },
    },
    legend: {
      type: "scroll" as const,
      bottom: 0,
      data: props.data.map(
        (d) => `${d.exp_id} - ${d.model_name}`
      ),
    },
    radar: {
      indicator,
      center: ["50%", "45%"],
      radius: "60%",
      shape: "polygon" as const,
      name: {
        textStyle: {
          fontSize: 12,
          color: "#303133",
        },
      },
      splitArea: {
        areaStyle: {
          color: ["rgba(64,158,255,0.02)", "rgba(64,158,255,0.05)"],
        },
      },
    },
    series,
  };
});
</script>

<style scoped>
.radar-container {
  background: #fff;
  border-radius: 8px;
  padding: 12px;
  height: 100%;
  min-height: 420px;
}

.chart-instance {
  width: 100%;
  height: 420px;
}
</style>
