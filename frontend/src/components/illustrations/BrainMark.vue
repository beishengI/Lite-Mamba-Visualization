<!--
  BrainMark.vue
  内联脑肿瘤图示，用于替换所有 "§" 符号位置。
  - 默认 14px（与 § 字号一致），可用 size prop 调整
  - 单色：默认 accent 色（var(--accent)）
  - 与 § 文字在 eyebrow 中的位置、间距完全一致
  - 4 种主题：mark（默认 - 章节标记）/ point（点）/ tumor（带肿瘤高亮）
-->
<template>
  <svg
    class="brain-mark"
    :class="`brain-mark--${theme}`"
    :width="size"
    :height="size"
    viewBox="0 0 16 16"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    role="img"
    :aria-label="alt"
  >
    <!-- 脑部轮廓（简化版：心形 + 沟回曲线） -->
    <g :stroke="color" stroke-width="1" fill="none" stroke-linecap="round" stroke-linejoin="round">
      <path
        d="M 8 1.5
           C 5 1.5, 3 3.5, 3 6
           C 1.8 6.5, 1.4 8, 2.2 9
           C 2.2 11, 4 13, 6 13
           C 6.8 14, 7.4 14.5, 8 14.5
           C 8.6 14.5, 9.2 14, 10 13
           C 12 13, 13.8 11, 13.8 9
           C 14.6 8, 14.2 6.5, 13 6
           C 13 3.5, 11 1.5, 8 1.5 Z"
        :fill="fillColor"
      />
      <!-- 中线（虚线）-->
      <line x1="8" y1="2" x2="8" y2="14" stroke-dasharray="0.6 0.6" :stroke="color" stroke-width="0.4" />
      <!-- 沟回（简化）-->
      <path d="M 5 4 C 5.4 4.6, 5.4 5.4, 5 6" />
      <path d="M 11 4 C 10.6 4.6, 10.6 5.4, 11 6" />
      <path d="M 5 8 C 5.4 8.6, 5.4 9.4, 5 10" />
      <path d="M 11 8 C 10.6 8.6, 10.6 9.4, 11 10" />
    </g>
    <!-- 肿瘤高亮（仅 tumor 主题）-->
    <circle
      v-if="theme === 'tumor'"
      cx="6.2"
      cy="7.8"
      r="1.6"
      :fill="tumorColor"
      opacity="0.7"
    />
    <circle
      v-if="theme === 'tumor'"
      cx="6.2"
      cy="7.8"
      r="2.4"
      :stroke="tumorColor"
      stroke-width="0.4"
      stroke-dasharray="0.4 0.4"
      fill="none"
      opacity="0.6"
    />
    <!-- 中央点（point 主题）-->
    <circle
      v-if="theme === 'point'"
      cx="8"
      cy="8"
      r="1.2"
      :fill="color"
    />
  </svg>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    size?: number
    /** 主题：mark（默认）/ point（中心点）/ tumor（带肿瘤高亮）*/
    theme?: 'mark' | 'point' | 'tumor'
    color?: string
    fillColor?: string
    tumorColor?: string
    alt?: string
  }>(),
  {
    size: 14,
    theme: 'mark',
    color: 'var(--accent, #0c5e57)',
    fillColor: 'rgba(12, 94, 87, 0.12)',
    tumorColor: '#f59e0b',
    alt: '脑肿瘤',
  }
)

// 不需要计算属性，仅保留 props
const _ = computed(() => props.size)
</script>

<style scoped>
.brain-mark {
  display: inline-block;
  vertical-align: -0.15em;
  flex-shrink: 0;
  user-select: none;
}
</style>
