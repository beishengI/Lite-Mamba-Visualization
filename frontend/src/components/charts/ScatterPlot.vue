<template>
  <div class="scatter-container">
    <VChart
      v-if="chartOption"
      :option="chartOption"
      autoresize
      class="chart-instance"
    />
    <el-empty v-else description="暂无散点数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { ScatterChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import VChart from "vue-echarts";
import type { ScatterPoint } from "../../types";
import {
  TOKENS,
  getGroupColor,
  makeAxisStyle,
  makeTooltipStyle,
  makeLegendStyle,
} from "../../utils/chartTheme";

use([ScatterChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);

const props = defineProps<{
  data: ScatterPoint[];
  xLabel: string;
  yLabel: string;
}>();

const chartOption = computed(() => {
  if (!props.data || props.data.length === 0) return null;

  // 按 exp_group 分组
  const groups = new Map<string, ScatterPoint[]>();
  for (const pt of props.data) {
    if (!groups.has(pt.exp_group)) {
      groups.set(pt.exp_group, []);
    }
    groups.get(pt.exp_group)!.push(pt);
  }

  // 计算气泡大小缩放
  const allSizes = props.data.map((d) => d.size);
  const maxSize = Math.max(...allSizes);
  const minSize = Math.min(...allSizes);
  const sizeRange = maxSize - minSize || 1;

  const series = Array.from(groups.entries()).map(([group, points]) => ({
    name: group,
    type: "scatter" as const,
    data: points.map((p) => ({
      value: [p.x, p.y, p.size],
      exp_id: p.exp_id,
      model_name: p.model_name,
    })),
    symbolSize: (val: any) => {
      const s = val[2] ?? val;
      return 10 + ((s - minSize) / sizeRange) * 30;
    },
    itemStyle: {
      color: getGroupColor(group),
      opacity: 0.75,
      borderColor: TOKENS.surface,
      borderWidth: 1.5,
    },
    emphasis: {
      itemStyle: { opacity: 1, borderWidth: 2 },
      label: {
        show: true,
        formatter: (p: any) => `${p.data.exp_id}`,
        fontSize: 12,
        fontWeight: 600,
        color: TOKENS.ink1,
      },
    },
  }));

  const axisStyle = makeAxisStyle();
  return {
    tooltip: {
      trigger: "item" as const,
      ...makeTooltipStyle(),
      formatter: (params: any) => {
        const d = params.data;
        if (!d) return "";
        return `
          <strong>${d.exp_id}</strong> - ${d.model_name}<br/>
          ${props.xLabel}: <strong>${d.value[0].toFixed(4)}</strong><br/>
          ${props.yLabel}: <strong>${d.value[1].toFixed(4)}</strong><br/>
          Params: <strong>${d.value[2].toFixed(2)}M</strong>
        `;
      },
    },
    legend: {
      type: "scroll" as const,
      data: Array.from(groups.keys()),
      ...makeLegendStyle(),
    },
    grid: {
      left: 65,
      right: 30,
      top: 20,
      bottom: 45,
    },
    xAxis: {
      type: "value" as const,
      name: props.xLabel,
      nameTextStyle: {
        color: TOKENS.ink3,
        fontSize: 12,
        fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
      },
      nameLocation: "center" as const,
      nameGap: 30,
      ...axisStyle,
      axisLabel: {
        ...axisStyle.axisLabel,
        formatter: (v: number) => v.toFixed(2),
      },
    },
    yAxis: {
      type: "value" as const,
      name: props.yLabel,
      nameTextStyle: {
        color: TOKENS.ink3,
        fontSize: 12,
        fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
      },
      nameLocation: "center" as const,
      nameGap: 40,
      ...axisStyle,
      axisLabel: {
        ...axisStyle.axisLabel,
        formatter: (v: number) => v.toFixed(2),
      },
    },
    series,
  };
});
</script>

<style scoped>
.scatter-container {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-3);
  height: 100%;
  min-height: 400px;
}

.chart-instance {
  width: 100%;
  height: 400px;
}
</style>
