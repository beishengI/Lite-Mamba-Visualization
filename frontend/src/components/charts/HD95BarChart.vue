<template>
  <div class="bar-chart-container">
    <VChart
      v-if="chartOption"
      :option="chartOption"
      :loading="experiments.length === 0"
      autoresize
      class="chart-instance"
    />
    <el-empty v-else description="暂无数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { BarChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import VChart from "vue-echarts";
import type { ExperimentWithMetric } from "../../types";
import {
  REGION_COLORS,
  makeAxisStyle,
  makeTooltipStyle,
  makeLegendStyle,
  makeAnimationStyle,
  makeBarSeriesEmphasis,
} from "../../utils/chartTheme";

use([
  BarChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  CanvasRenderer,
]);

const props = defineProps<{
  experiments: ExperimentWithMetric[];
}>();

const chartOption = computed(() => {
  if (!props.experiments || props.experiments.length === 0) return null;

  const expIds = props.experiments.map((e) => e.exp_id);
  const regions = ["TC", "WT", "ET"];

  const series = regions.map((region) => ({
    name: region,
    type: "bar" as const,
    ...makeBarSeriesEmphasis(10),
    itemStyle: { color: REGION_COLORS[region], borderRadius: [2, 2, 0, 0] },
    data: props.experiments.map((exp) => {
      const key = `hd95_${region.toLowerCase()}` as keyof typeof exp.metric;
      return +(exp.metric?.[key] ?? 0).toFixed(2);
    }),
  }));

  return {
    ...makeAnimationStyle(),
    tooltip: {
      trigger: "axis" as const,
      ...makeTooltipStyle(),
      formatter: (params: any[]) => {
        const idx = params[0].dataIndex;
        const exp = props.experiments[idx];
        let html = `<strong>${exp.exp_id} - ${exp.model_name}</strong><br/>`;
        params.forEach((p: any) => {
          html += `${p.marker} ${p.seriesName}: <strong>${p.value}</strong><br/>`;
        });
        return html;
      },
    },
    legend: { data: regions, ...makeLegendStyle() },
    grid: {
      left: 50,
      right: 20,
      top: 36,
      bottom: 50,
    },
    xAxis: {
      type: "category" as const,
      data: expIds,
      ...makeAxisStyle(),
      axisLabel: {
        ...makeAxisStyle().axisLabel,
        rotate: 45,
      },
    },
    yAxis: {
      type: "value" as const,
      name: "HD95",
      nameTextStyle: {
        color: "#7A7A7A",
        fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
      },
      ...makeAxisStyle(),
      axisLabel: {
        ...makeAxisStyle().axisLabel,
        formatter: (v: number) => v.toFixed(1),
      },
    },
    series,
  };
});
</script>

<style scoped>
.bar-chart-container {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-3);
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 400px;
  box-sizing: border-box;
}
.chart-instance {
  width: 100%;
  flex: 1 1 auto;
  min-height: 0;
}
</style>
