<template>
  <div class="thumbnail-grid">
    <!-- 搜索框 -->
    <div class="search-pane">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索病例 ID..."
        size="small"
        :prefix-icon="Search"
        clearable
      />
      <span class="search-count mono">{{ filteredCases.length }}/{{ sortedCases.length }}</span>
    </div>

    <div v-if="loading" class="grid-loading">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载病例列表...</span>
    </div>
    <div v-else class="grid-scroll">
      <div
        v-for="c in filteredCases"
        :key="c.case_id"
        class="grid-item"
        :class="{ active: selectedCaseId === c.case_id }"
        @click="selectCase(c)"
      >
        <div class="item-thumb">
          <span class="item-index mono">{{ c.id }}</span>
          <img
            v-if="!failedIds[c.case_id]"
            :src="thumbUrl(c)"
            :alt="c.case_id"
            class="thumb-img"
            loading="lazy"
            decoding="async"
            fetchpriority="low"
            @error="onThumbError(c.case_id)"
          />
        </div>
        <div class="item-label">{{ c.case_id }}</div>
      </div>
      <div v-if="filteredCases.length === 0" class="grid-empty">
        <el-icon><FolderDelete /></el-icon>
        <span>{{ searchKeyword ? '无匹配病例' : '暂无病例数据' }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { Loading, FolderDelete, Search } from '@element-plus/icons-vue'
import type { Case } from '../../types'

const props = defineProps<{
  cases: Case[]
  loading: boolean
  modelValue: Case | null
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', val: Case): void
}>()

const searchKeyword = ref('')

// 缩略图失败时隐藏 img，露出底层编号占位；未加载完成时 img 无像素，编号自然可见
const failedIds = ref<Record<string, boolean>>({})

function thumbUrl(c: Case): string {
  return `/api/cases/${encodeURIComponent(c.case_id)}/thumbnail?modality=t1c&size=96`
}

function onThumbError(id: string) {
  failedIds.value[id] = true
}

const sortedCases = computed(() => {
  return [...props.cases].sort((a, b) => a.id - b.id)
})

const filteredCases = computed(() => {
  if (!searchKeyword.value.trim()) return sortedCases.value
  const kw = searchKeyword.value.trim().toLowerCase()
  return sortedCases.value.filter(c =>
    c.case_id.toLowerCase().includes(kw) || String(c.id).includes(kw)
  )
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
  min-height: 0; /* 允许内部 grid-scroll 在 flex 容器中正确滚动 */
  background: var(--surface);
}

/* 搜索面板 */
.search-pane {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-3);
  border-bottom: 1px solid var(--rule);
  background: var(--surface-sunk);
}

.search-pane :deep(.el-input__wrapper) {
  background: var(--surface);
  box-shadow: 0 0 0 1px var(--rule) inset;
  border-radius: var(--r-soft);
}

.search-pane :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--rule-strong) inset;
}

.search-pane :deep(.el-input.is-focus .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--accent) inset;
}

.search-count {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  white-space: nowrap;
  flex-shrink: 0;
}

.grid-loading {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  color: var(--ink-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  padding: var(--sp-5);
}

.grid-empty {
  grid-column: 1 / -1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  color: var(--ink-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  padding: var(--sp-5) var(--sp-4);
}

.grid-scroll {
  flex: 1;
  min-height: 0; /* flex 子项允许收缩，overflow-y 才能生效 */
  overflow-y: auto;
  padding: var(--sp-2);
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--sp-2);
  align-content: start;
}

.grid-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-1);
  padding: var(--sp-2) var(--sp-1);
  border: 1px solid transparent;
  border-radius: var(--r-soft);
  cursor: pointer;
  transition: border-color var(--t-fast), background var(--t-fast);
  background: var(--paper-soft);
}

.grid-item:hover {
  background: var(--surface-sunk);
  border-color: var(--rule-strong);
}

.grid-item.active {
  background: var(--accent-soft);
  border-color: var(--accent);
}

.item-thumb {
  position: relative;
  width: 100%;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--rule);
  border-radius: var(--r-subtle);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--ink-3);
  letter-spacing: var(--ls-meta);
  overflow: hidden;
}

.item-index {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.thumb-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.grid-item.active .item-thumb {
  background: var(--accent);
  color: #FFFFFF;
  box-shadow: inset 0 0 0 2px var(--accent);
}

.item-label {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--ink-2);
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.grid-item.active .item-label {
  color: var(--accent);
  font-weight: 500;
}
</style>
