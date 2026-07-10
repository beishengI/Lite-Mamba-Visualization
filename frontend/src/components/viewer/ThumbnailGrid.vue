<template>
  <div class="thumbnail-grid">
    <div v-if="loading" class="grid-loading">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载病例列表...</span>
    </div>
    <div v-else class="grid-scroll">
      <div
        v-for="c in sortedCases"
        :key="c.case_id"
        class="grid-item"
        :class="{ active: selectedCaseId === c.case_id }"
        @click="selectCase(c)"
      >
        <div class="item-thumb">
          <span class="item-index">{{ c.id }}</span>
        </div>
        <div class="item-label">{{ c.case_id }}</div>
      </div>
      <div v-if="sortedCases.length === 0" class="grid-empty">
        <el-icon><FolderDelete /></el-icon>
        <span>暂无病例数据</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Loading, FolderDelete } from '@element-plus/icons-vue'
import type { Case } from '../../types'

const props = defineProps<{
  cases: Case[]
  loading: boolean
  modelValue: Case | null
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', val: Case): void
}>()

const sortedCases = computed(() => {
  return [...props.cases].sort((a, b) => a.id - b.id)
})

const selectedCaseId = computed(() => props.modelValue?.case_id ?? '')

function selectCase(c: Case) {
  emit('update:modelValue', c)
}
</script>

<style scoped>
.thumbnail-grid {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
}

.grid-loading {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #909399;
  font-size: 13px;
  padding: 24px;
}

.grid-empty {
  grid-column: 1 / -1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #909399;
  font-size: 13px;
  padding: 40px 24px;
}

.grid-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  align-content: start;
}

.grid-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 4px;
  border: 2px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
}

.grid-item:hover {
  background: #ecf5ff;
  border-color: #b3d8ff;
}

.grid-item.active {
  background: #ecf5ff;
  border-color: #00a896;
}

.item-thumb {
  width: 100%;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #e4e7ed;
  border-radius: 4px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
}

.item-label {
  font-size: 11px;
  color: #606266;
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}
</style>
