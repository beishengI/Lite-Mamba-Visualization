import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Case } from '../types'

export const useViewerStore = defineStore('viewer', () => {
  const currentCase = ref<Case | null>(null)
  const currentSlice = ref(64)
  const plane = ref<'axial' | 'sagittal' | 'coronal'>('axial')
  const opacity = ref(0.5)
  const leftExpId = ref<string | null>(null)
  const rightExpId = ref<string | null>(null)

  function setCase(c: Case) {
    currentCase.value = c
    currentSlice.value = 64
  }

  function setPlane(p: 'axial' | 'sagittal' | 'coronal') {
    plane.value = p
  }

  return {
    currentCase,
    currentSlice,
    plane,
    opacity,
    leftExpId,
    rightExpId,
    setCase,
    setPlane,
  }
})
