<!--
  SkeletonChart.vue
  图表占位骨架屏。
  - 模拟图表结构的浅灰色块
  - 含细微"光斑"扫过动画
  - 自适应不同高度
  - 配合 LazyChart 使用
-->
<template>
  <div
    class="skeleton-chart"
    :style="{ height: typeof height === 'number' ? height + 'px' : height }"
    :aria-busy="true"
    aria-label="图表加载中"
  >
    <!-- 装饰网格 -->
    <svg
      class="skeleton-svg"
      viewBox="0 0 100 50"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <!-- 坐标轴 -->
      <line x1="6" y1="44" x2="96" y2="44" stroke="var(--rule)" stroke-width="0.2" vector-effect="non-scaling-stroke" />
      <line x1="6" y1="4" x2="6" y2="44" stroke="var(--rule)" stroke-width="0.2" vector-effect="non-scaling-stroke" />

      <!-- 网格 -->
      <line x1="6" y1="34" x2="96" y2="34" stroke="var(--rule)" stroke-width="0.1" stroke-dasharray="0.5 0.5" vector-effect="non-scaling-stroke" />
      <line x1="6" y1="24" x2="96" y2="24" stroke="var(--rule)" stroke-width="0.1" stroke-dasharray="0.5 0.5" vector-effect="non-scaling-stroke" />
      <line x1="6" y1="14" x2="96" y2="14" stroke="var(--rule)" stroke-width="0.1" stroke-dasharray="0.5 0.5" vector-effect="non-scaling-stroke" />

      <!-- 柱形占位（可变数量）-->
      <g v-for="i in bars" :key="i">
        <rect
          :x="8 + (i - 1) * (90 / bars)"
          :y="44 - (20 + (i * 7) % 24)"
          :width="(90 / bars) * 0.6"
          :height="20 + (i * 7) % 24"
          rx="0.5"
          class="skeleton-bar"
        />
      </g>

      <!-- 折线占位（可选）-->
      <path
        v-if="type === 'line'"
        d="M 8 30 L 20 22 L 32 26 L 44 18 L 56 24 L 68 16 L 80 20 L 92 14"
        fill="none"
        stroke="var(--rule-strong)"
        stroke-width="0.3"
        class="skeleton-line"
        vector-effect="non-scaling-stroke"
      />

      <!-- 散点占位（可选）-->
      <g v-if="type === 'scatter'">
        <circle v-for="(p, i) in scatterPoints" :key="i" :cx="p.x" :cy="p.y" r="0.6" class="skeleton-bar" />
      </g>
    </svg>

    <!-- 扫光效果 -->
    <div class="skeleton-shimmer" aria-hidden="true"></div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    height?: number | string
    type?: 'bar' | 'line' | 'scatter' | 'mixed'
    bars?: number
  }>(),
  { height: 320, type: 'bar', bars: 12 }
)

const scatterPoints = computed(() =>
  Array.from({ length: 8 }, () => ({
    x: 8 + Math.random() * 84,
    y: 6 + Math.random() * 36,
  }))
)
</script>

<style scoped>
.skeleton-chart {
  position: relative;
  width: 100%;
  background: var(--paper);
  border-radius: var(--r-soft, 6px);
  overflow: hidden;
  box-shadow: inset 0 0 0 1px var(--rule);
}

.skeleton-svg {
  width: 100%;
  height: 100%;
  display: block;
}

.skeleton-bar {
  fill: var(--rule-strong, rgba(0, 0, 0, 0.12));
  animation: bar-pulse 1.4s ease-in-out infinite;
}

.skeleton-line {
  stroke: var(--rule-strong, rgba(0, 0, 0, 0.18));
  stroke-dasharray: 30 100;
  stroke-dashoffset: 0;
  animation: line-flow 1.6s linear infinite;
}

.skeleton-shimmer {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    100deg,
    transparent 30%,
    rgba(255, 255, 255, 0.5) 50%,
    transparent 70%
  );
  transform: translateX(-100%);
  animation: shimmer 2.2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
  pointer-events: none;
}

@keyframes bar-pulse {
  0%, 100% { opacity: 0.45; }
  50% { opacity: 0.7; }
}

@keyframes line-flow {
  from { stroke-dashoffset: 0; }
  to { stroke-dashoffset: -130; }
}

@keyframes shimmer {
  from { transform: translateX(-100%); }
  to { transform: translateX(100%); }
}

@media (prefers-reduced-motion: reduce) {
  .skeleton-bar,
  .skeleton-line,
  .skeleton-shimmer {
    animation: none;
  }
}
</style>
