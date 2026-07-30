<!--
  LazyChart — 延迟挂载的 ECharts 包装器
  ───────────────────────────────────────────────────────────
  设计动机：Distribution 等页面同时挂载 8+ ECharts，导致路由切换卡顿。
  解决方案：仅当图表进入视口（或即将进入）时挂载 VChart，
            首屏可见的图表立即挂载，避免"先看见空区再看见图"的闪烁。

  用法：
    <LazyChart :option="diceOption" :height="280" />
    <LazyChart :option="boxOption" :height="320" root-margin="200px" />

  Props：
    - option:  ECharts 配置对象（响应式更新 option 仍然生效）
    - height:  容器高度（px 或带单位的字符串），用于占位高度
    - rootMargin: IntersectionObserver 的 rootMargin（默认 '200px'，提前 200px 挂载）
    - notIntersectFallback: 不可见时是否挂载（默认 false）
-->
<template>
  <div
    class="lazy-chart"
    ref="rootRef"
    :style="{ height: typeof height === 'number' ? `${height}px` : height }"
  >
    <VChart
      v-if="shouldMount"
      class="chart"
      :option="option"
      :autoresize="true"
    />
    <SkeletonChart
      v-else
      :height="height"
      :type="skeletonType"
      :bars="skeletonBars"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from "vue";
import VChart from "vue-echarts";
import SkeletonChart from "./SkeletonChart.vue";

const props = withDefaults(
  defineProps<{
    option: Record<string, unknown>;
    height?: number | string;
    rootMargin?: string;
    /** 若为 true，可见性检测失败时（老浏览器）也会挂载 */
    fallback?: boolean;
    skeletonType?: "bar" | "line" | "scatter" | "mixed";
    skeletonBars?: number;
  }>(),
  {
    height: 320,
    rootMargin: "200px",
    fallback: true,
    skeletonType: "bar",
    skeletonBars: 12,
  },
);

const rootRef = ref<HTMLElement | null>(null);
const shouldMount = ref(false);
let observer: IntersectionObserver | null = null;

function mount() {
  shouldMount.value = true;
}

onMounted(() => {
  // 没有 IntersectionObserver 兜底直接挂载
  if (typeof IntersectionObserver === "undefined") {
    if (props.fallback) mount();
    return;
  }

  // 首屏可见性检测：尽量提前挂载
  if (rootRef.value) {
    const rect = rootRef.value.getBoundingClientRect();
    const viewportH =
      window.innerHeight || document.documentElement.clientHeight;
    // 当前已经在视口里 OR 距离视口底部 < rootMargin，立即挂载
    const isAboveFold = rect.top < viewportH + 200;
    if (isAboveFold) {
      mount();
      return;
    }
  }

  // 否则挂 IntersectionObserver，等用户滚动到附近时再挂载
  observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          mount();
          observer?.disconnect();
          observer = null;
          break;
        }
      }
    },
    { rootMargin: props.rootMargin, threshold: 0.01 },
  );
  if (rootRef.value) observer.observe(rootRef.value);
});

onBeforeUnmount(() => {
  observer?.disconnect();
  observer = null;
});

// 若 option 变为空 / 错误，立即撤销挂载
watch(
  () => props.option,
  (val) => {
    if (!val || (typeof val === "object" && Object.keys(val).length === 0)) {
      shouldMount.value = false;
    }
  },
);
</script>

<style scoped>
.lazy-chart {
  width: 100%;
  position: relative;
  contain: layout style;
}
</style>
