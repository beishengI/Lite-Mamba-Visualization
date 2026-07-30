/**
 * useStagger — 编排式动画触发器
 * ────────────────────────────────────────────────────────────
 * 用法：
 *   const visible = useStagger(count, { stagger: 60, initialDelay: 100 })
 *   // visible.value = [true, false, false, ...]
 *   // 在模板里用 v-for + :class="visible[i] ? 'is-in' : ''"
 *
 * 适用场景：不能直接用 StaggerReveal 组件时（如要按条件触发）
 */
import { ref, onMounted } from 'vue'

interface StaggerOptions {
  /** 每个元素的延迟（ms），默认 60 */
  stagger?: number
  /** 初始延迟（ms），默认 0 */
  initialDelay?: number
  /** 是否尊重 prefers-reduced-motion，默认 true */
  respectMotion?: boolean
}

export function useStagger(count: number, opts: StaggerOptions = {}) {
  const { stagger = 60, initialDelay = 0, respectMotion = true } = opts

  const visible = ref<boolean[]>(Array.from({ length: count }, () => false))

  onMounted(() => {
    if (respectMotion && typeof window !== 'undefined'
      && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      visible.value = Array.from({ length: count }, () => true)
      return
    }
    for (let i = 0; i < count; i++) {
      window.setTimeout(() => {
        visible.value[i] = true
      }, initialDelay + i * stagger)
    }
  })

  return visible
}
