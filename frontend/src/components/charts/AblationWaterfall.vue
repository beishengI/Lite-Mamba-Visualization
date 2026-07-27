<template>
  <div class="waterfall-container">
    <VChart
      v-if="chartOption"
      :option="chartOption"
      autoresize
      class="chart-instance"
    />
    <el-empty v-else description="暂无消融数据" />
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { use } from "echarts/core";
import { BarChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import VChart from "vue-echarts";
import type { AblationResult } from "../../types";
import {
  TOKENS,
  makeAxisStyle,
  makeTooltipStyle,
} from "../../utils/chartTheme";

use([BarChart, GridComponent, TooltipComponent, CanvasRenderer]);

const props = defineProps<{
  data: AblationResult[];
}>();

const chartOption = computed(() => {
  if (!props.data || props.data.length === 0) return null;

  const steps = props.data.map((d) => d.step);
  const deltas = props.data.map((d) => d.delta_dice_avg);

  // 计算累积值
  const cumulative: number[] = [];
  let sum = 0;
  for (let i = 0; i < deltas.length; i++) {
    sum += deltas[i];
    cumulative.push(sum);
  }

  // Waterfall: invisible base + visible delta
  const baseData: number[] = [];
  const deltaData: number[] = [];
  const deltaColors: string[] = [];

  for (let i = 0; i < deltas.length; i++) {
    const prev = i === 0 ? 0 : cumulative[i - 1];
    const delta = deltas[i];

    if (delta >= 0) {
      baseData.push(prev);
      deltaData.push(delta);
    } else {
      baseData.push(prev + delta);
      deltaData.push(-delta);
    }
    // 用设计令牌信号色替代 Element Plus 默认 success/danger
    deltaColors.push(delta >= 0 ? TOKENS.signalPos : TOKENS.signalNeg);
  }

  // 连接线 (辅助显示瀑布走向)
  const connectorData = deltas.map((_, i) => cumulative[i]);

  const axisStyle = makeAxisStyle();
  return {
    tooltip: {
      trigger: "axis" as const,
      ...makeTooltipStyle(),
      formatter: (params: any[]) => {
        const idx = params[0].dataIndex;
        const d = props.data[idx];
        let html = `<strong>${d.step} - ${d.label}</strong><br/>`;
        html += `Dice: <strong>${d.dice_avg.toFixed(4)}</strong><br/>`;
        html += `ΔDice: <strong>${d.delta_dice_avg >= 0 ? "+" : ""}${d.delta_dice_avg.toFixed(4)}</strong><br/>`;
        html += `HD95: <strong>${d.hd95_avg.toFixed(2)}</strong><br/>`;
        html += `ΔHD95: <strong>${d.delta_hd95_avg >= 0 ? "+" : ""}${d.delta_hd95_avg.toFixed(2)}</strong><br/>`;
        html += `Params: <strong>${d.cumulative_params.toFixed(2)}M</strong> (Δ${d.delta_params >= 0 ? "+" : ""}${d.delta_params.toFixed(2)}M)<br/>`;
        html += `FLOPs: <strong>${d.cumulative_flops.toFixed(2)}G</strong> (Δ${d.delta_flops >= 0 ? "+" : ""}${d.delta_flops.toFixed(2)}G)`;
        return html;
      },
    },
    grid: {
      left: 60,
      right: 30,
      top: 20,
      bottom: 50,
    },
    xAxis: {
      type: "category" as const,
      data: steps,
      ...axisStyle,
      axisLabel: {
        ...axisStyle.axisLabel,
        fontSize: 12,
        interval: 0,
      },
      axisTick: { alignWithLabel: true },
    },
    yAxis: {
      type: "value" as const,
      name: "ΔDice (累积)",
      nameTextStyle: {
        color: TOKENS.ink3,
        fontSize: 12,
        fontFamily: "IBM Plex Sans, PingFang SC, sans-serif",
      },
      ...axisStyle,
      axisLabel: {
        ...axisStyle.axisLabel,
        formatter: (v: number) => v.toFixed(3),
      },
    },
    series: [
      {
        name: "基线",
        type: "bar",
        stack: "waterfall",
        barWidth: 40,
        itemStyle: {
          color: "transparent",
          borderColor: "transparent",
        },
        emphasis: { itemStyle: { color: "transparent" } },
        data: baseData,
        silent: true,
      },
      {
        name: "变化量",
        type: "bar",
        stack: "waterfall",
        barWidth: 40,
        itemStyle: {
          borderRadius: [3, 3, 0, 0],
          color: (p: any) => deltaColors[p.dataIndex],
        },
        data: deltaData,
        label: {
          show: true,
          position: "top",
          formatter: (p: any) => {
            const d = props.data[p.dataIndex];
            return `${d.delta_dice_avg >= 0 ? "+" : ""}${d.delta_dice_avg.toFixed(4)}`;
          },
          fontSize: 11,
          color: TOKENS.ink3,
          fontWeight: 500,
        },
      },
      {
        name: "连接线",
        type: "line",
        data: connectorData,
        symbol: "none",
        lineStyle: {
          color: TOKENS.ink4,
          width: 1,
          type: "dashed",
        },
        silent: true,
        z: 1,
      },
    ],
  };
});
</script>

<style scoped>
.waterfall-container {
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
