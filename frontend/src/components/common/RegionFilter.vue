<template>
  <div class="region-filter">
    <span class="filter-label">区域筛选：</span>
    <el-checkbox-group v-model="selectedRegions" @change="emitChange">
      <el-checkbox
        v-for="item in regions"
        :key="item.value"
        :label="item.value"
        :style="{ '--region-color': item.color }"
      >
        <span class="region-label">
          <span class="region-dot" :style="{ background: item.color }" />
          {{ item.label }}
        </span>
      </el-checkbox>
    </el-checkbox-group>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const emit = defineEmits<{
  (e: 'change', regions: string[]): void
}>()

const regions = [
  { label: 'TC (肿瘤核心)', value: 'TC', color: '#E74C3C' },
  { label: 'WT (全肿瘤)', value: 'WT', color: '#2ECC71' },
  { label: 'ET (增强肿瘤)', value: 'ET', color: '#3498DB' },
]

const selectedRegions = ref<string[]>(['TC', 'WT', 'ET'])

function emitChange(val: string[]) {
  emit('change', val)
}
</script>

<style scoped>
.region-filter {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.filter-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.region-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.region-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}
</style>
