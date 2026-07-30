<!--
  TiltCard.vue
  ────────────────────────────────────────────────────────────────
  灵感：ReactBits.dev 的 TiltCard 组件。

  特点：
  - 3D 倾斜（perspective + rotateX/Y）
  - 跟随光标位置变化的"高光斑"（radial gradient）
  - 平滑过渡 + 离开时回弹
  - 尊重 prefers-reduced-motion
  - 完全由 CSS 变量驱动，可被父组件覆盖

  用法：
  <TiltCard :tiltMax="6" :glare="true">
    <h3>...</h3>
    <p>...</p>
  </TiltCard>
-->
<template>
  <div
    class="tilt-card"
    :class="{ 'is-tilting': isTilting }"
    :style="tiltStyle"
    @pointermove="onPointerMove"
    @pointerenter="onPointerEnter"
    @pointerleave="onPointerLeave"
    @focusin="onPointerEnter"
    @focusout="onPointerLeave"
  >
    <div class="tilt-content">
      <slot />
    </div>
    <!-- 高光层（glare）：跟随光标位置的径向渐变 -->
    <div
      v-if="glare"
      class="tilt-glare"
      :class="{ 'is-active': isTilting }"
      :style="glareStyle"
      aria-hidden="true"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'

interface Props {
  /** 最大倾斜角度（度，默认 6） */
  tiltMax?: number
  /** 缩放比例（默认 1.02，离开时回弹） */
  scale?: number
  /** 过渡速度（ms，默认 400） */
  speed?: number
  /** 是否启用高光斑（默认 true） */
  glare?: boolean
  /** 高光最大透明度（0-1，默认 0.06） */
  glareOpacity?: number
  /** 是否反转（true 表示倾斜方向相反） */
  reverse?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  tiltMax: 6,
  scale: 1.02,
  speed: 400,
  glare: true,
  glareOpacity: 0.06,
  reverse: false,
})

const isTilting = ref(false)
const pointerX = ref(0.5) // 0~1 相对位置
const pointerY = ref(0.5)

/** 倾斜计算：中心为 0.5 */
const tiltStyle = computed(() => {
  const x = (pointerX.value - 0.5) * 2 // -1 ~ 1
  const y = (pointerY.value - 0.5) * 2
  const dir = props.reverse ? -1 : 1
  const rotateY = x * props.tiltMax * dir
  const rotateX = -y * props.tiltMax * dir
  return {
    transform: isTilting.value
      ? `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) scale(${props.scale})`
      : `perspective(800px) rotateX(0deg) rotateY(0deg) scale(1)`,
    transitionDuration: `${props.speed}ms`,
  }
})

/** 高光位置 */
const glareStyle = computed(() => ({
  background: `radial-gradient(circle at ${pointerX.value * 100}% ${pointerY.value * 100}%, rgba(255,255,255,${props.glareOpacity}), transparent 60%)`,
  opacity: isTilting.value ? 1 : 0,
  transitionDuration: `${props.speed}ms`,
}))

function onPointerMove(e: PointerEvent) {
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  pointerX.value = (e.clientX - rect.left) / rect.width
  pointerY.value = (e.clientY - rect.top) / rect.height
}

function onPointerEnter() {
  isTilting.value = true
}

function onPointerLeave() {
  isTilting.value = false
  // 回中
  pointerX.value = 0.5
  pointerY.value = 0.5
}
</script>

<style scoped>
.tilt-card {
  position: relative;
  display: block;
  transform-style: preserve-3d;
  will-change: transform;
  transition: transform cubic-bezier(0.16, 1, 0.3, 1), box-shadow cubic-bezier(0.16, 1, 0.3, 1);
  cursor: default;
}

.tilt-content {
  position: relative;
  z-index: 1;
  transform: translateZ(0); /* 提升层叠上下文 */
}

.tilt-glare {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 2;
  mix-blend-mode: overlay;
  transition: opacity cubic-bezier(0.16, 1, 0.3, 1);
}

.is-tilting {
  /* 倾斜时加一个非常克制的阴影（不是浮夸的 glow） */
  box-shadow: 0 6px 18px -10px rgba(26, 26, 26, 0.18),
              0 1px 0 var(--rule);
}

@media (prefers-reduced-motion: reduce) {
  .tilt-card,
  .tilt-glare {
    transition: none !important;
    transform: none !important;
  }
}
</style>
