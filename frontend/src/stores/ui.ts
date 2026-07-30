/**
 * useUiStore — UI 增强开关的全局状态
 * ────────────────────────────────────────────────────────────
 * 控制是否启用新 UI 增强（颗粒覆盖、渐进揭示、数字翻牌、滚动揭示等）。
 *
 * 设计要点：
 * 1. 持久化到 localStorage，刷新后保留用户偏好
 * 2. 切换时同步 body.ui-enhanced 类（CSS 级联开关）
 * 3. 派发 DOM 事件 'ui-enhanced-changed'，让 v-reveal 等指令可以重新计算
 * 4. 默认开启（用户首次进入即可看到完整体验）
 */
import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const STORAGE_KEY = 'lite-mamba-ui-enhanced'
const ENABLED_DEFAULT = true

export const useUiStore = defineStore('ui', () => {
  // 从 localStorage 读取初始值（容错）
  const enhanced = ref<boolean>(loadInitial())

  function loadInitial(): boolean {
    if (typeof localStorage === 'undefined') return ENABLED_DEFAULT
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (raw === null) return ENABLED_DEFAULT
      return raw === 'true'
    } catch {
      return ENABLED_DEFAULT
    }
  }

  /** 切换开关 */
  function toggle() {
    enhanced.value = !enhanced.value
  }

  /** 直接设置 */
  function setEnabled(val: boolean) {
    enhanced.value = val
  }

  // 副作用：同步 body 类 + 派发事件 + 持久化
  watch(
    enhanced,
    (val) => {
      // 1. 同步 body 类（CSS 钩子）
      if (typeof document !== 'undefined') {
        document.body.classList.toggle('ui-enhanced', val)
      }
      // 2. 派发事件，让 v-reveal 指令重新计算
      if (typeof document !== 'undefined') {
        document.dispatchEvent(
          new CustomEvent('ui-enhanced-changed', { detail: { enabled: val } })
        )
      }
      // 3. 持久化
      try {
        localStorage.setItem(STORAGE_KEY, String(val))
      } catch {
        // ignore quota or private mode errors
      }
    },
    { immediate: true, flush: 'post' }
  )

  return { enhanced, toggle, setEnabled }
})
