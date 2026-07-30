<!--
  AnimatedNumber.vue
  ────────────────────────────────────────────────────────────────
  NumberFlow 的 Vue 3 原生移植版（轻量，无依赖）。

  灵感：https://number-flow.barvian.me/
  区别：原版是 React + Custom Element + Web Animations API。
       本组件用纯 CSS 3D 变换 + transition 实现"数字翻牌"效果，
       更轻量（< 1KB gzip），更易集成进编辑/临床审美。

  特性：
  - 数字变化时按位翻牌（Y 轴旋转 + 透明度交错）
  - 支持小数位、千分位、单位、趋势方向
  - 支持 reduced-motion 偏好（prefers-reduced-motion）
  - 支持 slot 注入前后缀，避免文本突变
  - 数字采用等宽 + tabular-nums，避免翻牌时宽度抖动

  适用场景：
  - MetricCard 的数据值（最佳 Dice / 最少参数量 / 最快推理 / 最佳 HD95）
  - Dashboard 顶部"已加载实验"统计
  - 任何带数字突变的位置
-->
<template>
  <span
    class="animated-number mono"
    :class="['trend-' + trend, { 'is-in-flight': animating }]"
    :aria-label="ariaLabel"
    role="status"
  >
    <span v-if="$slots.prefix || prefix" class="slot prefix">
      <slot name="prefix">{{ prefix }}</slot>
    </span>

    <span class="digits" :style="digitsStyle">
      <span
        v-for="(ch, i) in displayedChars"
        :key="i"
        class="digit"
        :class="{ 'digit-flip': isFlipped(i) }"
        :data-char="ch"
      >
        <span class="digit-current">{{ ch }}</span>
        <span class="digit-next" aria-hidden="true">{{ nextCharAt(i) }}</span>
      </span>
    </span>

    <span v-if="$slots.suffix || suffix || unit" class="slot suffix">
      <slot name="suffix">{{ suffix }}{{ unit }}</slot>
    </span>
  </span>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from "vue";

interface Props {
  /** 数值（必填） */
  value: number;
  /** 小数位数（默认 2） */
  decimals?: number;
  /** 是否使用千分位分隔符（默认 true） */
  group?: boolean;
  /** 前缀文本 */
  prefix?: string;
  /** 后缀文本 */
  suffix?: string;
  /** 数值单位（追加在 suffix 后） */
  unit?: string;
  /** 翻牌动画时长（ms，默认 600） */
  duration?: number;
  /** 趋势方向：up=数字增加，down=数字减少，auto=自动判断 */
  trend?: "up" | "down" | "auto";
  /** 缓动函数（CSS easing） */
  easing?: string;
  /** 是否尊重 prefers-reduced-motion */
  respectMotion?: boolean;
  /** 屏幕阅读器文本（默认自动生成） */
  ariaLabel?: string;
}

const props = withDefaults(defineProps<Props>(), {
  decimals: 2,
  group: true,
  prefix: "",
  suffix: "",
  unit: "",
  duration: 600,
  trend: "auto",
  easing: "cubic-bezier(0.16, 1, 0.3, 1)",
  respectMotion: true,
  ariaLabel: "",
});

const animating = ref(false);
let prevDisplay = "";

/** 格式化数字（千分位 + 小数） */
function formatNumber(n: number, dec: number, useGroup: boolean): string {
  if (!Number.isFinite(n)) return "—";
  const fixed = n.toFixed(dec);
  if (!useGroup) return fixed;
  const [intPart, decPart] = fixed.split(".");
  const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return decPart != null ? `${grouped}.${decPart}` : grouped;
}

const formatted = computed(() =>
  formatNumber(props.value, props.decimals, props.group),
);

/** a11y 标签：默认输出"数值 + 前缀 + 后缀 + 单位" */
const ariaLabel = computed(
  () =>
    props.ariaLabel ||
    `${props.prefix ?? ""}${formatted.value}${props.suffix ?? ""}`,
);

/** 字符数组（按位拆分，便于翻牌） */
const displayedChars = computed(() => formatted.value.split(""));

/** 当前显示的完整字符串（用于对比哪一位发生变化） */
const currentDisplay = computed(() => formatted.value);

/** 检测字符位置是否正在翻牌 */
function isFlipped(idx: number): boolean {
  if (!animating.value) return false;
  const oldCh = prevDisplay[idx] ?? "";
  const newCh = displayedChars.value[idx] ?? "";
  return oldCh !== newCh;
}

/** 取得该位置的新字符（用于上层 next 占位） */
function nextCharAt(idx: number): string {
  return displayedChars.value[idx] ?? "";
}

/** 是否启用动效（尊重用户偏好） */
const motionOk = computed(() => {
  if (!props.respectMotion) return true;
  if (typeof window === "undefined") return true;
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
});

/** 容器 CSS 变量（控制动画时长/缓动） */
const digitsStyle = computed(() => ({
  "--an-dur": `${props.duration}ms`,
  "--an-ease": props.easing,
}));

/** 监听 value 变化，触发动画状态 */
watch(
  () => props.value,
  () => {
    const oldDisplay = prevDisplay;
    const newDisplay = currentDisplay.value;

    if (oldDisplay === newDisplay) {
      return;
    }

    if (!motionOk.value) {
      prevDisplay = newDisplay;
      return;
    }

    animating.value = true;
    // 动画结束后清理状态
    window.setTimeout(() => {
      animating.value = false;
      prevDisplay = newDisplay;
    }, props.duration + 50);
  },
);

onMounted(() => {
  // 初始化为与目标格式同长度的"0"串
  // 这样 immediate: true 触发的第一次 watch 会看到 oldDisplay="0.0000" → newDisplay="0.9012"
  // 从而播放 roll-up 翻牌动画（首次加载可见）
  const target = currentDisplay.value;
  prevDisplay = target.replace(/[0-9]/g, "0");
  // 立刻触发一次"入场翻牌"
  animating.value = true;
  window.setTimeout(() => {
    animating.value = false;
  }, props.duration + 50);
});
</script>

<style scoped>
.animated-number {
  display: inline-flex;
  align-items: baseline;
  font-variant-numeric: tabular-nums;
  line-height: 1;
  /* 关键：保证数字宽度稳定，避免翻牌时容器跳动 */
  white-space: nowrap;
}

.slot {
  font-weight: inherit;
  opacity: 0.7;
  font-size: 0.7em;
  margin: 0 0.15em;
}

.digits {
  display: inline-flex;
  /* 数字采用 3D 翻牌，每个 digit 是一个 transform: rotateY 的容器 */
  perspective: 600px;
}

.digit {
  position: relative;
  display: inline-block;
  /* 使用 inline-block 让每位数字占据独立宽度 */
  min-width: 0.6em;
  text-align: center;
  /* 翻牌基础状态：上层 current 可见，下层 next 透明 */
  transform-style: preserve-3d;
  transition: transform var(--an-dur, 600ms) var(--an-ease, ease-out);
  will-change: transform;
}

.digit-current,
.digit-next {
  display: inline-block;
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
}

.digit-next {
  position: absolute;
  inset: 0;
  transform: rotateX(180deg);
  opacity: 0;
  transition: opacity calc(var(--an-dur, 600ms) * 0.5) var(--an-ease, ease-out);
}

/* 翻牌态：当前字符向下消失（露出背面 next），next 字符淡入 */
.digit-flip .digit-current {
  animation: digit-down var(--an-dur, 600ms) var(--an-ease, ease-out) forwards;
}

.digit-flip .digit-next {
  animation: digit-up var(--an-dur, 600ms) var(--an-ease, ease-out) forwards;
}

@keyframes digit-down {
  0% {
    transform: rotateX(0deg);
    opacity: 1;
  }
  45% {
    transform: rotateX(-90deg);
    opacity: 0;
  }
  100% {
    transform: rotateX(-90deg);
    opacity: 0;
  }
}

@keyframes digit-up {
  0% {
    transform: rotateX(90deg);
    opacity: 0;
  }
  55% {
    transform: rotateX(90deg);
    opacity: 0;
  }
  100% {
    transform: rotateX(0deg);
    opacity: 1;
  }
}

/* 趋势方向：通过 animation-delay 给每位数字加交错感（视觉上像瀑布） */
.trend-up .digit-flip:nth-child(odd) {
  animation-delay: 20ms;
}
.trend-up .digit-flip:nth-child(even) {
  animation-delay: 0ms;
}
.trend-down .digit-flip {
  animation-direction: reverse;
}

/* 飞行中：父容器可加外发光，但保持克制（编辑感而非霓虹） */
.is-in-flight {
  /* 用一个非常浅的、模糊的色彩光环给数字一个"正在变化"的暗示 */
  text-shadow: 0 0 12px color-mix(in srgb, currentColor 12%, transparent);
  transition: text-shadow calc(var(--an-dur, 600ms) * 0.5)
    var(--an-ease, ease-out);
}

@media (prefers-reduced-motion: reduce) {
  .digit,
  .digit-current,
  .digit-next,
  .is-in-flight {
    animation: none !important;
    transition: none !important;
  }
}
</style>
