<!--
  MagneticButton.vue
  ────────────────────────────────────────────────────────────────
  灵感：ReactBits.dev 的 Magnetic Button。

  用途：让按钮"被磁铁吸引"——光标靠近时按钮向光标方向轻微位移，
       离开时回弹到原位。给人"这按钮有反应"的物理感。

  两种用法：
  1. 独立按钮（默认）：
     <MagneticButton @click="...">点击</MagneticButton>
     → 自动应用按钮样式（背景/边框/内边距）

  2. 包装现有元素（unstyle）：
     <MagneticButton tag="div" unstyle>
       <router-link to="...">链接</router-link>
     </MagneticButton>
     → 只施加磁吸效果，样式由内部元素决定

  Props：
    - tag: 渲染元素（默认 'button'）
    - strength: 位移强度 0-1（默认 0.25）
    - speed: 回弹过渡 ms（默认 350）
    - range: 影响半径 px（默认 80）
    - unstyle: 是否不应用内置按钮样式（默认 false）

  与设计语言的关系：
  - 临床/编辑审美里克制是原则，所以 strength 默认设小（0.25）
  - 不用 fill 发光、scale 缩放等"AI 卡片感"效果
  - 仅用 transform: translate，纯物理位移
-->
<template>
  <component
    :is="tag"
    ref="rootRef"
    class="magnetic-button"
    :class="[
      { 'is-attracted': active, 'is-unstyled': unstyle },
      { 'is-primary': primary },
      { 'is-loading': loading },
    ]"
    :style="style"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
    @pointermove="onMove"
    @pointerenter="onEnter"
    @pointerleave="onLeave"
    @focusin="onEnter"
    @focusout="onLeave"
    @click="onClick"
  >
    <span v-if="loading" class="magnetic-loader" aria-hidden="true" />
    <span class="magnetic-inner">
      <slot />
    </span>
  </component>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";

interface Props {
  /** 渲染标签 */
  tag?: string;
  /** 位移强度（0-1，0=不动，1=全位偏移），默认 0.25 */
  strength?: number;
  /** 过渡速度（ms），默认 350 */
  speed?: number;
  /** 影响半径（像素），光标距元素多少 px 内才生效，默认 80 */
  range?: number;
  /** 关闭内置按钮样式（让内部元素自己定义样式），默认 false */
  unstyle?: boolean;
  /** 主样式：深色背景 + 白字（默认浅色） */
  primary?: boolean;
  /** 加载中（带 spinner + 禁用） */
  loading?: boolean;
  /** 禁用 */
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  tag: "button",
  strength: 0.25,
  speed: 350,
  range: 80,
  unstyle: false,
  primary: false,
  loading: false,
  disabled: false,
});

const emit = defineEmits<{
  (e: "click", evt: MouseEvent): void;
}>();

const rootRef = ref<HTMLElement | null>(null);
const active = ref(false);
const offsetX = ref(0);
const offsetY = ref(0);

const style = computed(() => ({
  transform: `translate(${offsetX.value}px, ${offsetY.value}px)`,
  transitionDuration: `${props.speed}ms`,
}));

function onEnter() {
  if (props.disabled || props.loading) return;
  active.value = true;
}

function onLeave() {
  active.value = false;
  offsetX.value = 0;
  offsetY.value = 0;
}

function onMove(e: PointerEvent) {
  if (props.disabled || props.loading) return;
  const el = rootRef.value;
  if (!el) return;
  const rect = el.getBoundingClientRect();
  const cx = e.clientX - (rect.left + rect.width / 2);
  const cy = e.clientY - (rect.top + rect.height / 2);
  // 计算光标到元素中心的距离，超出 range 则按比例衰减
  const dist = Math.hypot(cx, cy);
  const range = Math.max(rect.width, rect.height) / 2 + props.range;
  const factor = Math.max(0, 1 - dist / range);
  // 限制最大位移 = 元素尺寸 × strength
  const maxX = rect.width * props.strength;
  const maxY = rect.height * props.strength;
  offsetX.value =
    (cx / Math.max(dist, 1)) * Math.min(maxX, Math.abs(cx)) * factor;
  offsetY.value =
    (cy / Math.max(dist, 1)) * Math.min(maxY, Math.abs(cy)) * factor;
}

function onClick(e: MouseEvent) {
  if (props.disabled || props.loading) {
    e.preventDefault();
    e.stopImmediatePropagation();
    return;
  }
  emit("click", e);
}
</script>

<style scoped>
.magnetic-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  position: relative;
  /* 磁吸过渡：与 MagneticButton.style 合并 */
  transition-property: transform, background, color, border-color, box-shadow;
  will-change: transform;
  /* 用 cubic-bezier(0.16, 1, 0.3, 1) 制造"被吸住"的弹性 */
  transition-timing-function: cubic-bezier(0.16, 1, 0.3, 1);
}

/* 内置按钮样式（仅在 unstyle=false 时生效）*/
.magnetic-button:not(.is-unstyled) {
  background: var(--surface);
  color: var(--ink-1);
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-soft);
  padding: var(--sp-2) var(--sp-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 500;
  letter-spacing: var(--ls-meta);
  cursor: pointer;
  text-decoration: none;
  transition:
    background var(--t-fast),
    color var(--t-fast),
    border-color var(--t-fast),
    box-shadow var(--t-fast);
}

.magnetic-button:not(.is-unstyled):not(.is-primary):not(:disabled):hover {
  background: var(--paper-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.magnetic-button.is-primary {
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}

.magnetic-button.is-primary:not(:disabled):hover {
  background: color-mix(in srgb, var(--accent) 90%, #000 10%);
  box-shadow: 0 2px 0 color-mix(in srgb, var(--accent) 80%, #000 20%);
}

.magnetic-button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.magnetic-button:disabled,
.magnetic-button.is-loading {
  cursor: not-allowed;
  opacity: 0.65;
  pointer-events: none;
}

.magnetic-inner {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  pointer-events: none;
}

.magnetic-loader {
  width: 12px;
  height: 12px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: magnetic-spin 0.7s linear infinite;
  pointer-events: none;
}

@keyframes magnetic-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .magnetic-button {
    transform: none !important;
  }
  .magnetic-loader {
    animation: none;
  }
}
</style>
