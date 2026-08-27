<template>
  <div class="experiment-picker">
    <!-- 顶部工具栏：搜索 + 分组筛选 + 收藏切换 -->
    <div class="picker-toolbar">
      <div class="search-field">
        <el-autocomplete
          :model-value="store.searchKeyword"
          @update:model-value="onSearchInput"
          @select="onSuggestionSelect"
          :fetch-suggestions="fetchSuggestions"
          :prefix-icon="Search"
          placeholder="按编号或模型名搜索，点击建议直接勾选..."
          size="small"
          clearable
          value-key="label"
          popper-class="exp-suggest-popper"
          style="width: 100%"
        >
          <template #default="{ item }">
            <div class="suggest-item">
              <span class="suggest-id mono">{{ item.exp_id }}</span>
              <span class="suggest-name">{{ item.model_name }}</span>
              <span class="suggest-group mono">{{ groupLabel(item.exp_group) }}</span>
              <el-icon
                v-if="store.selectedIds.includes(item.exp_id)"
                class="suggest-check"
                :size="12"
              >
                <Check />
              </el-icon>
            </div>
          </template>
        </el-autocomplete>
      </div>
      <div class="group-chips">
        <span class="chips-label">分组</span>
        <button
          v-for="g in store.availableGroups"
          :key="g"
          class="chip"
          :class="{ active: store.groupFilter.includes(g) }"
          @click="store.toggleGroupFilter(g)"
        >
          {{ groupLabel(g) }}
        </button>
      </div>
      <div class="filter-toggles">
        <button
          class="toggle-btn"
          :class="{ active: aiPanelOpen }"
          @click="aiPanelOpen = !aiPanelOpen"
        >
          <el-icon :size="12"><MagicStick /></el-icon>
          <span>AI 语义检索</span>
        </button>
        <button
          class="toggle-btn"
          :class="{ active: store.showFavoritesOnly }"
          @click="store.setFavoritesOnly(!store.showFavoritesOnly)"
        >
          <el-icon :size="12">
            <component :is="store.showFavoritesOnly ? 'StarFilled' : 'Star'" />
          </el-icon>
          <span>仅看收藏</span>
          <span class="count-badge mono">{{ store.favoriteIds.length }}</span>
        </button>
        <button
          v-if="hasActiveFilter"
          class="toggle-btn"
          @click="store.clearFilters"
        >
          <el-icon :size="12"><RefreshLeft /></el-icon>
          <span>清筛选</span>
        </button>
      </div>
    </div>

    <!-- AI 语义检索面板（BGE-M3） -->
    <div v-if="aiPanelOpen" class="ai-search-panel">
      <div class="ai-search-row">
        <input
          v-model="aiQuery"
          class="ai-search-input"
          placeholder="用自然语言描述想找的实验，如：参数最少且 Dice 最高的轻量模型..."
          :disabled="aiSearching"
          @keydown.enter="onAiSearch"
        />
        <button class="ai-search-btn" :disabled="aiSearching || !aiQuery.trim()" @click="onAiSearch">
          <el-icon :size="13" :class="{ 'is-loading': aiSearching }"><Search /></el-icon>
          <span>{{ aiSearching ? "检索中..." : "语义检索" }}</span>
        </button>
      </div>
      <p v-if="aiError" class="ai-search-error">{{ aiError }}</p>
      <div v-if="aiResults.length > 0" class="ai-result-list">
        <button
          v-for="item in aiResults"
          :key="item.exp_id"
          class="ai-result-chip"
          :class="{ selected: store.selectedIds.includes(item.exp_id) }"
          :title="item.summary"
          @click="onAiResultClick(item.exp_id)"
        >
          <span class="mono chip-id">{{ item.exp_id }}</span>
          <span class="chip-name">{{ item.model_name }}</span>
          <span class="mono chip-score">{{ (item.score * 100).toFixed(1) }}%</span>
        </button>
        <span class="ai-result-hint">点击勾选对应实验</span>
      </div>
    </div>

    <!-- 批量操作行 -->
    <div class="batch-row">
      <el-checkbox
        :indeterminate="isIndeterminate"
        :model-value="isAllFilteredSelected"
        @change="handleSelectAllFiltered"
      >
        {{ isAllFilteredSelected ? '取消全选' : '全选当前筛选' }}
      </el-checkbox>
      <button class="link-btn" @click="store.selectFavorites" :disabled="store.favoriteIds.length === 0">
        选所有收藏
      </button>
      <button class="link-btn" @click="store.clearSelection" :disabled="store.selectedIds.length === 0">
        清空选择
      </button>
      <span class="count-text">
        已选 <strong class="mono">{{ store.selectedIds.length }}</strong>
        / 共 <strong class="mono">{{ store.experiments.length }}</strong>
        <span v-if="store.filteredExperiments.length !== store.experiments.length">
          · 筛选后 <strong class="mono">{{ store.filteredExperiments.length }}</strong>
        </span>
      </span>
    </div>

    <!-- 实验列表（分组） -->
    <div class="picker-list" v-loading="store.loading">
      <div v-if="store.filteredExperiments.length === 0" class="empty-state">
        <el-icon :size="28"><Search /></el-icon>
        <p>未匹配到任何实验</p>
        <button v-if="hasActiveFilter" class="link-btn" @click="store.clearFilters">清除筛选</button>
      </div>

      <div
        v-for="(exps, group) in store.filteredGroupedExperiments"
        :key="group"
        class="group-section"
      >
        <header class="group-head">
          <span class="group-name">{{ groupLabel(group) }}</span>
          <span class="group-count mono">{{ exps.length }}</span>
        </header>
        <ul class="group-list">
          <li
            v-for="exp in exps"
            :key="exp.exp_id"
            class="exp-row"
            :class="{ selected: isSelected(exp.exp_id) }"
          >
            <el-checkbox
              :model-value="isSelected(exp.exp_id)"
              @change="store.toggleSelect(exp.exp_id)"
            />
            <button
              class="star-btn"
              :class="{ active: store.isFavorite(exp.exp_id) }"
              @click.stop="store.toggleFavorite(exp.exp_id)"
              :aria-label="store.isFavorite(exp.exp_id) ? '取消收藏' : '加入收藏'"
            >
              <el-icon :size="14">
                <component :is="store.isFavorite(exp.exp_id) ? 'StarFilled' : 'Star'" />
              </el-icon>
            </button>
            <span class="exp-id mono">{{ exp.exp_id }}</span>
            <span class="exp-name">{{ exp.model_name }}</span>
            <span v-if="exp.metric" class="exp-metric mono">
              D={{ formatNum(exp.metric.dice_avg) }}
            </span>
            <span v-if="exp.metric" class="exp-metric mono">
              H={{ formatNum(exp.metric.hd95_avg) }}
            </span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { Search, RefreshLeft, Check, MagicStick } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useExperimentStore } from '../../stores/experiment'
import { searchExperiments } from '../../api/ai'
import type { ExperimentSearchItem } from '../../api/ai'
import type { ExperimentWithMetric } from '../../types'

const GROUP_LABELS: Record<string, string> = {
  baseline: '基线模型',
  width: '宽度消融',
  ablation: '模块消融',
  comparison: 'SOTA对比',
  final: '最终模型',
}

const store = useExperimentStore()

// ===== AI 语义检索（BGE-M3）=====
const aiPanelOpen = ref(false)
const aiQuery = ref('')
const aiSearching = ref(false)
const aiError = ref('')
const aiResults = ref<ExperimentSearchItem[]>([])

async function onAiSearch() {
  const q = aiQuery.value.trim()
  if (!q || aiSearching.value) return
  aiSearching.value = true
  aiError.value = ''
  aiResults.value = []
  try {
    const res = await searchExperiments(q, 5)
    aiResults.value = res.items
    if (res.items.length === 0) aiError.value = '未检索到相关实验'
  } catch (e: any) {
    const detail = e?.response?.data?.detail || e?.message || '检索失败'
    aiError.value = typeof detail === 'string' ? detail : JSON.stringify(detail)
    ElMessage.error('AI 语义检索失败，请确认 BGE-M3 服务可用')
  } finally {
    aiSearching.value = false
  }
}

function onAiResultClick(expId: string) {
  if (!store.selectedIds.includes(expId)) {
    store.selectedIds = [...store.selectedIds, expId]
  } else {
    store.selectedIds = store.selectedIds.filter((id) => id !== expId)
  }
}

// 搜索框：输入时同步过滤下方列表
function onSearchInput(value: string) {
  store.setSearch(value)
}

// 搜索框：下拉建议数据源
function fetchSuggestions(query: string, cb: (results: any[]) => void) {
  const kw = query.trim().toLowerCase()
  if (!kw) {
    // 无关键字时：展示前 10 个实验，方便快速选择
    const top = store.experiments.slice(0, 10).map(toSuggestion)
    cb(top)
    return
  }
  const matched = store.experiments
    .filter(
      (e) =>
        e.exp_id.toLowerCase().includes(kw) ||
        e.model_name.toLowerCase().includes(kw)
    )
    .slice(0, 20)
    .map(toSuggestion)
  cb(matched)
}

function toSuggestion(e: ExperimentWithMetric) {
  return {
    exp_id: e.exp_id,
    model_name: e.model_name,
    exp_group: e.exp_group,
    label: `${e.exp_id} ${e.model_name}`,
    raw: e,
  }
}

// 搜索框：点击建议直接勾选该实验（不取消已选）
function onSuggestionSelect(item: any) {
  const expId = item.exp_id as string
  if (!store.selectedIds.includes(expId)) {
    store.selectedIds = [...store.selectedIds, expId]
  }
  // 清空搜索框，避免下方列表只剩一个
  store.setSearch('')
}

const isAllFilteredSelected = computed(
  () =>
    store.filteredExperiments.length > 0 &&
    store.filteredExperiments.every((e) => store.selectedIds.includes(e.exp_id))
)

const isIndeterminate = computed(() => {
  const selectedInFilter = store.filteredExperiments.filter((e) =>
    store.selectedIds.includes(e.exp_id)
  )
  return (
    selectedInFilter.length > 0 &&
    selectedInFilter.length < store.filteredExperiments.length
  )
})

const hasActiveFilter = computed(
  () =>
    store.searchKeyword.trim() !== '' ||
    store.groupFilter.length > 0 ||
    store.showFavoritesOnly
)

function isSelected(expId: string): boolean {
  return store.selectedIds.includes(expId)
}

function handleSelectAllFiltered(val: boolean) {
  if (val) {
    store.selectAllFiltered()
  } else {
    // 仅移除当前筛选范围内的选择，保留筛选外的选择
    const filteredIds = new Set(store.filteredExperiments.map((e) => e.exp_id))
    store.selectedIds = store.selectedIds.filter((id) => !filteredIds.has(id))
  }
}

function groupLabel(group: string): string {
  return GROUP_LABELS[group] || group
}

function formatNum(v: number): string {
  return v.toFixed(3)
}
</script>

<style scoped>
.experiment-picker {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  overflow: hidden;
}

/* 顶部工具栏 */
.picker-toolbar {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-4);
  border-bottom: 1px solid var(--rule);
  background: var(--surface-sunk);
  flex-wrap: wrap;
}

.search-field {
  flex: 1;
  min-width: 200px;
  max-width: 320px;
}

.group-chips {
  display: flex;
  align-items: center;
  gap: var(--sp-1);
  flex-wrap: wrap;
}

.chips-label {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  margin-right: var(--sp-1);
}

.chip {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-pill);
  background: var(--surface);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-3);
  cursor: pointer;
  transition: all var(--t-fast);
}

.chip:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.chip.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

.filter-toggles {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-left: auto;
}

.toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-soft);
  background: var(--surface);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-3);
  cursor: pointer;
  transition: all var(--t-fast);
}

.toggle-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.toggle-btn.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 16px;
  padding: 0 5px;
  background: var(--rule-strong);
  color: var(--ink-2);
  border-radius: var(--r-pill);
  font-size: 10px;
  font-weight: 600;
}

.toggle-btn.active .count-badge {
  background: var(--accent);
  color: #FFFFFF;
}

/* 批量操作行 */
.batch-row {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-2) var(--sp-4);
  border-bottom: 1px solid var(--rule);
  background: var(--surface);
  flex-wrap: wrap;
}

.link-btn {
  background: none;
  border: none;
  padding: 0;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--accent);
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.link-btn:hover:not(:disabled) {
  color: var(--ink-1);
}

.link-btn:disabled {
  color: var(--ink-5);
  cursor: not-allowed;
  text-decoration: none;
}

.count-text {
  margin-left: auto;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

.count-text strong {
  color: var(--ink-1);
  font-weight: 500;
}

/* 列表区 */
.picker-list {
  max-height: 420px;
  overflow-y: auto;
  padding: var(--sp-2) 0;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-6);
  color: var(--ink-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
}

.empty-state p {
  margin: 0;
}

.group-section {
  margin-bottom: var(--sp-2);
}

.group-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: var(--sp-2) var(--sp-4);
  background: var(--surface-sunk);
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
}

.group-name {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-3);
}

.group-count {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-micro);
  color: var(--accent);
  font-weight: 500;
}

.group-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.exp-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-2) var(--sp-4);
  border-bottom: 1px solid var(--rule);
  transition: background var(--t-fast);
  cursor: default;
}

.exp-row:last-child {
  border-bottom: none;
}

.exp-row:hover {
  background: var(--paper-soft);
}

.exp-row.selected {
  background: var(--accent-soft);
}

.star-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border: none;
  background: transparent;
  color: var(--ink-5);
  cursor: pointer;
  padding: 0;
  transition: color var(--t-fast), transform var(--t-fast);
}

.star-btn:hover {
  color: var(--accent);
  transform: scale(1.1);
}

.star-btn.active {
  color: var(--accent);
}

.exp-id {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-meta);
  color: var(--ink-1);
  font-weight: 500;
  min-width: 56px;
}

.exp-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.exp-metric {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  flex-shrink: 0;
}

/* AI 语义检索面板 */
.ai-search-panel {
  padding: var(--sp-3) var(--sp-4);
  border-bottom: 1px solid var(--rule);
  background: var(--accent-soft);
}

.ai-search-row {
  display: flex;
  gap: var(--sp-2);
}

.ai-search-input {
  flex: 1;
  min-width: 0;
  padding: 6px 10px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-soft);
  background: var(--surface);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
  outline: none;
  transition: border-color var(--t-fast);
}

.ai-search-input:focus {
  border-color: var(--accent);
}

.ai-search-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 14px;
  border: 1px solid var(--accent);
  border-radius: var(--r-soft);
  background: var(--accent);
  color: #ffffff;
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  cursor: pointer;
  transition: opacity var(--t-fast);
  flex-shrink: 0;
}

.ai-search-btn:hover:not(:disabled) {
  background: var(--accent-deep);
}

.ai-search-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.ai-search-error {
  margin: var(--sp-2) 0 0;
  font-size: var(--fs-micro);
  color: var(--signal-neg);
}

.ai-result-list {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex-wrap: wrap;
  margin-top: var(--sp-2);
}

.ai-result-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-pill);
  background: var(--surface);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-2);
  cursor: pointer;
  transition: all var(--t-fast);
}

.ai-result-chip:hover {
  border-color: var(--accent);
}

.ai-result-chip.selected {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

.ai-result-chip .chip-id {
  font-weight: 600;
  color: var(--accent-ink);
}

.ai-result-chip.selected .chip-id {
  color: #ffffff;
}

.ai-result-chip .chip-score {
  color: var(--ink-4);
}

.ai-result-chip.selected .chip-score {
  color: rgba(255, 255, 255, 0.8);
}

.ai-result-hint {
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

@media (max-width: 768px) {
  .picker-toolbar {
    flex-direction: column;
    align-items: stretch;
  }
  .search-field {
    max-width: none;
  }
  .filter-toggles {
    margin-left: 0;
  }
  .exp-metric {
    display: none;
  }
}
</style>

<!-- 非 scoped：el-autocomplete 的 popper 渲染到 body，需要全局样式 -->
<style>
.exp-suggest-popper {
  width: auto !important;
  min-width: 360px;
}

.exp-suggest-popper .suggest-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 2px 0;
}

.exp-suggest-popper .suggest-id {
  font-variant-numeric: tabular-nums;
  font-size: 13px;
  color: #1A1A1A;
  font-weight: 500;
  min-width: 56px;
}

.exp-suggest-popper .suggest-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: #4A4A4A;
}

.exp-suggest-popper .suggest-group {
  font-size: 11px;
  color: #6A6A6A;
  background: #F5F2EC;
  padding: 1px 6px;
  border-radius: 3px;
  flex-shrink: 0;
}

.exp-suggest-popper .suggest-check {
  color: #2F7A3E;
  flex-shrink: 0;
}
</style>
