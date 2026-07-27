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
import {
  SERIES_PALETTE,
  TOKENS,
  makeTooltipStyle,
  makeLegendStyle,
} from "../../utils/chartTheme";

use([RadarChart, TooltipComponent, LegendComponent, RadarComponent, CanvasRenderer]);

const props = defineProps<{
  data: RadarData[];
}>();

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
      data: props.data.map((d, i) => {
        const color = SERIES_PALETTE[i % SERIES_PALETTE.length];
        return {
          name: `${d.exp_id} - ${d.model_name}`,
          value: d.dimensions.map((dim) =>
            normalize(dim.name, dim.value)
          ),
          lineStyle: { color },
          itemStyle: { color },
          areaStyle: { color, opacity: 0.1 },
        };
      }),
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
      ...makeTooltipStyle(),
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
      data: props.data.map(
        (d) => `${d.exp_id} - ${d.model_name}`
      ),
      ...makeLegendStyle(),
    },
    radar: {
      indicator,
      center: ["50%", "45%"],
      radius: "60%",
      shape: "polygon" as const,
      name: {
        textStyle: {
          fontSize: 12,
          color: TOKENS.ink2,
          fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
        },
      },
      axisName: {
        color: TOKENS.ink3,
      },
      splitLine: { lineStyle: { color: TOKENS.rule } },
      splitArea: {
        areaStyle: {
          color: ["rgba(0, 133, 122, 0.02)", "rgba(0, 133, 122, 0.05)"],
        },
      },
      axisLine: { lineStyle: { color: TOKENS.ruleStrong } },
    },
    series,
  };
});
</script>

<style scoped>
.radar-container {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-3);
  height: 100%;
  min-height: 420px;
}

.chart-instance {
  width: 100%;
  height: 420px;
}
</style>
