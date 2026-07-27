import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ExperimentWithMetric } from '../types'
import { fetchExperiments } from '../api/experiments'

const FAVORITES_KEY = 'exp-favorites'
const FILTER_KEY = 'exp-filter-state'

function loadFavorites(): string[] {
  try {
    const raw = localStorage.getItem(FAVORITES_KEY)
    return raw ? (JSON.parse(raw) as string[]) : []
  } catch {
    return []
  }
}

function loadFilterState(): { keyword: string; groups: string[]; favoritesOnly: boolean } {
  try {
    const raw = localStorage.getItem(FILTER_KEY)
    if (raw) return JSON.parse(raw)
  } catch {
    /* ignore */
  }
  return { keyword: '', groups: [], favoritesOnly: false }
}

export const useExperimentStore = defineStore('experiment', () => {
  const experiments = ref<ExperimentWithMetric[]>([])
  const selectedIds = ref<string[]>([])
  const loading = ref(false)

  // 筛选与收藏状态
  const favoriteIds = ref<string[]>(loadFavorites())
  const searchKeyword = ref<string>(loadFilterState().keyword)
  const groupFilter = ref<string[]>(loadFilterState().groups)
  const showFavoritesOnly = ref<boolean>(loadFilterState().favoritesOnly)

  const selectedExperiments = computed(() =>
    experiments.value.filter((e) => selectedIds.value.includes(e.exp_id))
  )

  const groupedExperiments = computed(() => {
    const groups: Record<string, ExperimentWithMetric[]> = {}
    for (const exp of experiments.value) {
      if (!groups[exp.exp_group]) groups[exp.exp_group] = []
      groups[exp.exp_group].push(exp)
    }
    return groups
  })

  // 应用搜索/分组/收藏筛选后的实验列表
  const filteredExperiments = computed(() => {
    let list = experiments.value
    if (groupFilter.value.length > 0) {
      list = list.filter((e) => groupFilter.value.includes(e.exp_group))
    }
    if (showFavoritesOnly.value) {
      list = list.filter((e) => favoriteIds.value.includes(e.exp_id))
    }
    const kw = searchKeyword.value.trim().toLowerCase()
    if (kw) {
      list = list.filter(
        (e) =>
          e.exp_id.toLowerCase().includes(kw) ||
          e.model_name.toLowerCase().includes(kw)
      )
    }
    return list
  })

  const filteredGroupedExperiments = computed(() => {
    const groups: Record<string, ExperimentWithMetric[]> = {}
    for (const exp of filteredExperiments.value) {
      if (!groups[exp.exp_group]) groups[exp.exp_group] = []
      groups[exp.exp_group].push(exp)
    }
    return groups
  })

  const availableGroups = computed(() => {
    const set = new Set<string>()
    for (const exp of experiments.value) set.add(exp.exp_group)
    return Array.from(set)
  })

  async function loadExperiments(group?: string) {
    loading.value = true
    try {
      experiments.value = await fetchExperiments(group)
      if (selectedIds.value.length === 0 && experiments.value.length > 0) {
        selectedIds.value = [experiments.value[0].exp_id]
      }
    } finally {
      loading.value = false
    }
  }

  function toggleSelect(expId: string) {
    const idx = selectedIds.value.indexOf(expId)
    if (idx >= 0) {
      selectedIds.value.splice(idx, 1)
    } else {
      selectedIds.value.push(expId)
    }
  }

  function selectAll() {
    selectedIds.value = experiments.value.map((e) => e.exp_id)
  }

  function clearSelection() {
    selectedIds.value = []
  }

  function selectAllFiltered() {
    selectedIds.value = filteredExperiments.value.map((e) => e.exp_id)
  }

  function selectFavorites() {
    selectedIds.value = [...favoriteIds.value]
  }

  function isFavorite(expId: string): boolean {
    return favoriteIds.value.includes(expId)
  }

  function toggleFavorite(expId: string) {
    const idx = favoriteIds.value.indexOf(expId)
    if (idx >= 0) {
      favoriteIds.value.splice(idx, 1)
    } else {
      favoriteIds.value.push(expId)
    }
    localStorage.setItem(FAVORITES_KEY, JSON.stringify(favoriteIds.value))
  }

  function setSearch(keyword: string) {
    searchKeyword.value = keyword
    persistFilterState()
  }

  function toggleGroupFilter(group: string) {
    const idx = groupFilter.value.indexOf(group)
    if (idx >= 0) {
      groupFilter.value.splice(idx, 1)
    } else {
      groupFilter.value.push(group)
    }
    persistFilterState()
  }

  function setFavoritesOnly(val: boolean) {
    showFavoritesOnly.value = val
    persistFilterState()
  }

  function clearFilters() {
    searchKeyword.value = ''
    groupFilter.value = []
    showFavoritesOnly.value = false
    persistFilterState()
  }

  function persistFilterState() {
    localStorage.setItem(
      FILTER_KEY,
      JSON.stringify({
        keyword: searchKeyword.value,
        groups: groupFilter.value,
        favoritesOnly: showFavoritesOnly.value,
      })
    )
  }

  return {
    experiments,
    selectedIds,
    loading,
    selectedExperiments,
    groupedExperiments,
    filteredExperiments,
    filteredGroupedExperiments,
    availableGroups,
    favoriteIds,
    searchKeyword,
    groupFilter,
    showFavoritesOnly,
    loadExperiments,
    toggleSelect,
    selectAll,
    clearSelection,
    selectAllFiltered,
    selectFavorites,
    isFavorite,
    toggleFavorite,
    setSearch,
    toggleGroupFilter,
    setFavoritesOnly,
    clearFilters,
  }
})
