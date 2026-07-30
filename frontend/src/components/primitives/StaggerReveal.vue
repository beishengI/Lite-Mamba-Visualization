<!--
  StaggerReveal.vue
  ────────────────────────────────────────────────────────────────
  灵感：amicro.vercel.app 的"页面加载时分层揭示"。

  原理：
  - 用 IntersectionObserver 监听元素进入视口
  - 元素子节点按 index 加 animation-delay，制造瀑布感
  - 默认触发一次（避免反复触发影响阅读）
  - 支持 reduced-motion

  适用场景：
  - Dashboard 顶部 4 个摘要卡（依次浮现）
  - 文章式分节（每节从下方淡入）
  - 任何需要"页面分批出现"的列表/网格

  用法：
  <StaggerReveal :stagger="60" :duration="500" tag="div" class="grid">
    <Card v-for="..." />
  </StaggerReveal>
-->
<template>
  <component
    :is="tag"
    v-if="enabled"
    ref="rootRef"
    class="stagger-reveal"
    :class="{ 'is-revealed': revealed }"
  >
    <slot />
  </component>
  <component :is="tag" v-else class="stagger-reveal-static">
    <slot />
  </component>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useUiStore } from '../../stores/ui'

interface Props {
  /** 渲染标签，默认 div */
  tag?: string
  /** 子元素之间的延迟（ms），默认 70 */
  stagger?: number
  /** 单个元素动画时长（ms），默认 500 */
  duration?: number
  /** 初始延迟（ms），默认 0 */
  initialDelay?: number
  /** 进入视口的阈值（0-1），默认 0.15 */
  threshold?: number
  /** 根边距（CSS 语法），默认 '0px 0px -10% 0px'（提前 10% 触发） */
  rootMargin?: string
  /** 进入方向，默认从下方 */
  from?: 'bottom' | 'top' | 'left' | 'right' | 'fade'
  /** 距离（px），默认 16 */
  distance?: number
  /** 是否只触发一次，默认 true */
  once?: boolean
  /** 是否启用动画（默认 true；当全局 UI 开关关闭时为 false） */
  enabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  tag: 'div',
  stagger: 70,
  duration: 500,
  initialDelay: 0,
  threshold: 0.15,
  rootMargin: '0px 0px -10% 0px',
  from: 'bottom',
  distance: 16,
  once: true,
  enabled: true,
})

const uiStore = useUiStore()
const rootRef = ref<HTMLElement | null>(null)
const revealed = ref(false)
let observer: IntersectionObserver | null = null
let childObserver: MutationObserver | null = null

/** 是否应启用动画（结合用户偏好 + 开关状态） */
const motionActive = (): boolean => {
  if (!uiStore.enhanced) return false
  if (typeof window === 'undefined') return true
  return !window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function clearAll() {
  if (observer) {
    observer.disconnect()
    observer = null
  }
  if (childObserver) {
    childObserver.disconnect()
    childObserver = null
  }
}

function applyStyles() {
  const root = rootRef.value
  if (!root) return
  const children = Array.from(root.children) as HTMLElement[]
  children.forEach((child, i) => {
    child.style.setProperty('--sr-delay', `${props.initialDelay + i * props.stagger}ms`)
    child.style.setProperty('--sr-duration', `${props.duration}ms`)
  })
}

function observe() {
  const root = rootRef.value
  if (!root) return

  applyStyles()

  observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          revealed.value = true
          if (props.once) observer?.disconnect()
        } else if (!props.once) {
          revealed.value = false
        }
      }
    },
    { threshold: props.threshold, rootMargin: props.rootMargin }
  )
  observer.observe(root)
}

/** 开关切换时重新初始化（受管 by ui-enhanced-changed 事件） */
function handleEnhancedChange() {
  clearAll()
  revealed.value = false
  if (rootRef.value) {
    const children = Array.from(rootRef.value.children) as HTMLElement[]
    children.forEach((c) => {
      c.style.removeProperty('opacity')
      c.style.removeProperty('transform')
    })
  }
  nextTickSafe(() => {
    if (motionActive()) {
      observe()
    } else {
      // 立即显示所有子元素
      revealed.value = true
    }
  })
}

function nextTickSafe(cb: () => void) {
  if (typeof window === 'undefined') return
  requestAnimationFrame(() => cb())
}

onMounted(() => {
  // 首次进入：根据开关决定是否启用动画
  if (motionActive()) {
    nextTickSafe(() => {
      observe()
      childObserver = new MutationObserver(() => applyStyles())
      if (rootRef.value) {
        childObserver.observe(rootRef.value, { childList: true })
      }
    })
  } else {
    // 不启用动画，直接显示
    revealed.value = true
  }

  // 监听全局开关变化
  document.addEventListener('ui-enhanced-changed', handleEnhancedChange)
})

onBeforeUnmount(() => {
  clearAll()
  document.removeEventListener('ui-enhanced-changed', handleEnhancedChange)
})
</script>

<style scoped>
.stagger-reveal {
  display: contents; /* 不破坏 grid/flex 布局 */
}

.stagger-reveal-static {
  display: contents;
}

/* 直接子元素默认状态：透明 + 位移 */
.stagger-reveal :deep(> *) {
  opacity: 0;
  transform: translateY(var(--sr-from-y, 12px)) translateX(var(--sr-from-x, 0));
  transition: opacity var(--sr-duration, 500ms) ease-out,
              transform var(--sr-duration, 500ms) cubic-bezier(0.16, 1, 0.3, 1);
  transition-delay: var(--sr-delay, 0ms);
  will-change: opacity, transform;
}

/* 触发揭示：恢复原位 */
.stagger-reveal.is-revealed :deep(> *) {
  opacity: 1;
  transform: translateY(0) translateX(0);
}

/* 方向变体 */
.stagger-reveal.from-top :deep(> *) {
  --sr-from-y: -12px;
}
.stagger-reveal.from-left :deep(> *) {
  --sr-from-x: -12px;
  --sr-from-y: 0;
}
.stagger-reveal.from-right :deep(> *) {
  --sr-from-x: 12px;
  --sr-from-y: 0;
}
.stagger-reveal.from-fade :deep(> *) {
  --sr-from-y: 0;
  --sr-from-x: 0;
}

@media (prefers-reduced-motion: reduce) {
  .stagger-reveal :deep(> *) {
    opacity: 1 !important;
    transform: none !important;
    transition: none !important;
  }
}
</style>
