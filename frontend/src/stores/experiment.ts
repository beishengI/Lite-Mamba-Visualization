import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { ExperimentWithMetric } from '../types'
import { fetchExperiments } from '../api/experiments'

export const useExperimentStore = defineStore('experiment', () => {
  const experiments = ref<ExperimentWithMetric[]>([])
  const selectedIds = ref<string[]>([])
  const loading = ref(false)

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

  return {
    experiments,
    selectedIds,
    loading,
    selectedExperiments,
    groupedExperiments,
    loadExperiments,
    toggleSelect,
    selectAll,
    clearSelection,
  }
})
