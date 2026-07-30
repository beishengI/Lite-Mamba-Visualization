<!--
  GrainOverlay.vue
  ────────────────────────────────────────────────────────────────
  灵感：radiant-shaders.com 的"颗粒/噪声"质感。

  作用：在页面最顶层覆盖一层非常浅的 SVG 颗粒纹理，
       给数字/卡片/整体页面增加"印刷品"质感，避免冷冰冰的纯色平铺。
       这是编辑/临床美学的关键一环：颗粒让"屏幕"看起来像"纸"。

  实现：
  - 用 SVG feTurbulence 生成噪声，再转 base64 背景图
  - mix-blend-mode: multiply 让颗粒与底色融合（不会覆盖文字）
  - pointer-events: none 不影响交互
  - opacity 极低（0.04-0.06），不喧宾夺主
  - 0 运行时开销（纯静态背景图）

  性能：
  - SVG turbulence 一次性生成，转 base64 后浏览器缓存
  - 不会触发 layout / paint
  - GPU 加速的 mix-blend-mode
-->
<template>
  <div
    class="grain-overlay"
    :class="{ 'grain-paper': variant === 'paper' }"
    :style="style as any"
    aria-hidden="true"
  />
</template>

<script setup lang="ts">
import { computed } from "vue";

interface Props {
  /** 颗粒强度（0-1），默认 0.05 */
  intensity?: number;
  /** 颗粒风格：fine=细腻（适合大面积）, paper=更粗（适合卡片） */
  variant?: "fine" | "paper";
  /** 是否固定到视口（fixed）/ 绝对定位 */
  fixed?: boolean;
  /** z-index */
  zIndex?: number;
  /** 混合模式：multiply=与暗色融合，overlay=中性 */
  blendMode?: "multiply" | "overlay" | "soft-light" | "screen";
}

const props = withDefaults(defineProps<Props>(), {
  intensity: 0.05,
  variant: "fine",
  fixed: true,
  zIndex: 1000,
  blendMode: "multiply",
});

/** 预生成 SVG 噪声（feTurbulence → base64） */
const noiseSvg = computed(() => {
  // 不同 variant 用不同的 baseFrequency
  const freq = props.variant === "paper" ? 0.85 : 1.6;
  const octaves = props.variant === "paper" ? 2 : 1;
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'>
    <filter id='n'>
      <feTurbulence type='fractalNoise' baseFrequency='${freq}' numOctaves='${octaves}' stitchTiles='stitch'/>
      <feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.6 0'/>
    </filter>
    <rect width='100%' height='100%' filter='url(#n)' opacity='${props.intensity}'/>
  </svg>`;
  return `url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`;
});

const style = computed(() => ({
  position: props.fixed ? ("fixed" as const) : ("absolute" as const),
  inset: "0",
  pointerEvents: "none",
  zIndex: props.zIndex,
  backgroundImage: noiseSvg.value,
  backgroundSize: props.variant === "paper" ? "180px 180px" : "220px 220px",
  mixBlendMode: props.blendMode,
  opacity: 1,
}));
</script>

<style scoped>
.grain-overlay {
  /* 容器本身无样式，所有视觉通过 backgroundImage 注入 */
  contain: strict;
}

.grain-paper {
  /* 纸张变体：把颗粒放大，更像旧纸/铜版纸 */
  background-size: 180px 180px !important;
}
</style>
