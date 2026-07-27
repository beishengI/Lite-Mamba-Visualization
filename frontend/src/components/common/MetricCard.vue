<template>
  <article class="metric-card">
    <header class="metric-header">
      <span class="metric-eyebrow">{{ kicker }}</span>
      <span v-if="icon" class="metric-icon" :style="{ color }">
        <el-icon :size="14">
          <component :is="icon" />
        </el-icon>
      </span>
    </header>

    <div class="metric-value mono" :style="{ color }">
      {{ formattedValue }}
      <span v-if="unit" class="metric-unit">{{ unit }}</span>
    </div>

    <div class="metric-title">{{ shortTitle }}</div>
    <div class="metric-foot">{{ footNote }}</div>
  </article>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  title: string
  value: number | string
  unit?: string
  color?: string
  icon?: string
}>()

// 把原 title "最佳 Dice — E016 Lite-Mamba" 拆成：
// kicker（"最佳 Dice"）+ shortTitle（"E016 · Lite-Mamba"）
const parts = computed(() => {
  const t = props.title || ''
  const dash = t.indexOf('—')
  if (dash === -1) return { kicker: '指标', shortTitle: t, footNote: '' }
  const kicker = t.slice(0, dash).trim()
  const rest = t.slice(dash + 1).trim()
  // rest 形如 "E016 Lite-Mamba" — 把第一个空格替换为 "·"
  const firstSpace = rest.indexOf(' ')
  if (firstSpace === -1) return { kicker, shortTitle: rest, footNote: '' }
  const id = rest.slice(0, firstSpace)
  const name = rest.slice(firstSpace + 1)
  return { kicker, shortTitle: id, footNote: name }
})

const kicker = computed(() => parts.value.kicker)
const shortTitle = computed(() => parts.value.shortTitle)
const footNote = computed(() => parts.value.footNote)

const formattedValue = computed(() => {
  if (typeof props.value === 'number') {
    return props.value.toLocaleString(undefined, {
      maximumFractionDigits: 4,
      minimumFractionDigits: 2,
    })
  }
  return props.value
})
</script>

<style scoped>
.metric-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-4) var(--sp-5);
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  position: relative;
  transition: border-color var(--t-fast), background var(--t-fast);
}

.metric-card:hover {
  border-color: var(--rule-strong);
  background: var(--paper-soft);
}

.metric-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-2);
}

.metric-eyebrow {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--ink-4);
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
}

.metric-icon {
  display: inline-flex;
  opacity: 0.6;
}

.metric-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-data);
  font-weight: 500;
  line-height: 1.1;
  color: var(--ink-1);
  letter-spacing: -0.01em;
  margin-top: var(--sp-1);
}

.metric-unit {
  font-size: var(--fs-meta);
  font-weight: 400;
  color: var(--ink-4);
  margin-left: var(--sp-1);
  letter-spacing: 0;
}

.metric-title {
  font-family: var(--font-mono);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-2);
  letter-spacing: var(--ls-meta);
}

.metric-foot {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  line-height: 1.4;
  /* 限制两行 */
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
