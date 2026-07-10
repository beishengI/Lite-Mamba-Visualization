<template>
  <div class="metric-card" :style="{ borderLeftColor: color }">
    <div class="card-header">
      <el-icon v-if="icon" :size="18" :style="{ color }">
        <component :is="icon" />
      </el-icon>
      <span class="card-title">{{ title }}</span>
    </div>
    <div class="card-value" :style="{ color }">
      {{ formattedValue }}
      <span class="card-unit">{{ unit }}</span>
    </div>
  </div>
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
  background: #fff;
  border-radius: 8px;
  padding: 16px 20px;
  border-left: 4px solid #00a896;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  transition: box-shadow 0.2s;
}

.metric-card:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.card-title {
  font-size: 13px;
  color: #606266;
}

.card-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
  color: #303133;
}

.card-unit {
  font-size: 13px;
  font-weight: 400;
  color: #909399;
  margin-left: 4px;
}
</style>
