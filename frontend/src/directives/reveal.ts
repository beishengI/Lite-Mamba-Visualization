/**
 * vReveal — 滚动揭示指令
 * ────────────────────────────────────────────────────────────
 * 灵感：amicro.vercel.app 的"进入视口时优雅出现"。
 *
 * 用法：
 *   <div v-reveal>...</div>                              <!-- 基础：淡入上移 -->
 *   <div v-reveal="{ delay: 100, from: 'left' }">...</div>  <!-- 左滑入 -->
 *   <div v-reveal.once="false">...</div>                 <!-- 反复触发 -->
 *
 * 选项：
 *   - delay: 延迟（ms）
 *   - duration: 动画时长（ms）
 *   - from: 'bottom' | 'top' | 'left' | 'right' | 'fade'
 *   - distance: 位移距离（px）
 *   - threshold: 0-1
 *   - rootMargin: IntersectionObserver rootMargin
 *   - once: boolean（默认 true）
 *
 * 全局开关：
 *   - 通过 useUiStore().enhanced 控制
 *   - 监听 'ui-enhanced-changed' 事件，切换时重置所有 v-reveal 元素
 */
import type { Directive, DirectiveBinding } from 'vue'
import { useUiStore } from '../stores/ui'

interface RevealOptions {
  delay?: number
  duration?: number
  from?: 'bottom' | 'top' | 'left' | 'right' | 'fade'
  distance?: number
  threshold?: number
  rootMargin?: string
  once?: boolean
}

const DEFAULTS: Required<RevealOptions> = {
  delay: 0,
  duration: 500,
  from: 'bottom',
  distance: 16,
  threshold: 0.15,
  rootMargin: '0px 0px -10% 0px',
  once: true,
}

const motionOk = (): boolean => {
  if (typeof window === 'undefined') return true
  return !window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function resolveOpts(binding: DirectiveBinding<RevealOptions | undefined>): Required<RevealOptions> {
  const modifierOnce = (binding.modifiers as Record<string, boolean>).once === true
  const modifierRepeat = (binding.modifiers as Record<string, boolean>).repeat === true
  return {
    ...DEFAULTS,
    ...(binding.value ?? {}),
    once: modifierOnce ? true : modifierRepeat ? false : (binding.value?.once ?? DEFAULTS.once),
  }
}

function fromTransform(from: RevealOptions['from'], distance: number): string {
  const map: Record<string, string> = {
    bottom: `translateY(${distance}px)`,
    top: `translateY(-${distance}px)`,
    left: `translateX(-${distance}px)`,
    right: `translateX(${distance}px)`,
    fade: 'translateY(0)',
  }
  return map[from ?? 'bottom'] ?? map.bottom
}

function applyInitial(el: HTMLElement, opts: Required<RevealOptions>) {
  if (!motionOk()) {
    el.style.opacity = '1'
    el.style.transform = 'none'
    el.classList.add('is-revealed')
    return
  }
  el.style.opacity = '0'
  el.style.willChange = 'opacity, transform'
  el.style.transition = `opacity ${opts.duration}ms ease-out, transform ${opts.duration}ms cubic-bezier(0.16, 1, 0.3, 1)`
  el.style.transitionDelay = `${opts.delay}ms`
  el.style.transform = fromTransform(opts.from, opts.distance)
}

function applyReveal(el: HTMLElement) {
  el.style.opacity = '1'
  el.style.transform = 'translateY(0) translateX(0)'
  el.classList.add('is-revealed')
}

function applyShow(el: HTMLElement) {
  // 立即显示，无动画
  el.style.transition = 'none'
  el.style.opacity = '1'
  el.style.transform = 'none'
  el.classList.add('is-revealed')
  // 强制 reflow 后再恢复 transition（避免下一次 reveal 没有动画）
  void el.offsetHeight
  el.style.transition = ''
}

/** 全部受管元素（用于运行时切换） */
const managed: Array<{ el: HTMLElement; opts: Required<RevealOptions>; observer: IntersectionObserver | null }> = []
let listenerInstalled = false

function installListener() {
  if (listenerInstalled || typeof document === 'undefined') return
  listenerInstalled = true
  document.addEventListener('ui-enhanced-changed', ((e: CustomEvent) => {
    const enabled = e.detail?.enabled
    if (typeof enabled !== 'boolean') return
    // 重新评估所有 v-reveal 元素
    for (const item of managed) {
      // 清理旧的 observer
      if (item.observer) {
        item.observer.disconnect()
        item.observer = null
      }
      if (enabled) {
        // 重新应用初始隐藏态（如果元素未在视口中）
        item.el.classList.remove('is-revealed')
        applyInitial(item.el, item.opts)
        bindObserver(item)
      } else {
        // 立即显示
        applyShow(item.el)
      }
    }
  }) as EventListener)
}

function bindObserver(item: { el: HTMLElement; opts: Required<RevealOptions>; observer: IntersectionObserver | null }) {
  const { el, opts } = item
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          applyReveal(el)
          if (opts.once) observer.disconnect()
        } else if (!opts.once) {
          el.style.opacity = '0'
          el.style.transform = fromTransform(opts.from, opts.distance)
          el.classList.remove('is-revealed')
        }
      }
    },
    { threshold: opts.threshold, rootMargin: opts.rootMargin }
  )
  observer.observe(el)
  item.observer = observer
}

function bind(el: HTMLElement, binding: DirectiveBinding<RevealOptions | undefined>) {
  installListener()
  const opts = resolveOpts(binding)
  const uiStore = useUiStore()

  // 全局开关关闭时，直接显示，不挂观察器
  if (!uiStore.enhanced) {
    applyShow(el)
    // 仍要登记，将来用户开启时能重新计算
    managed.push({ el, opts, observer: null })
    return
  }

  applyInitial(el, opts)
  const item: { el: HTMLElement; opts: Required<RevealOptions>; observer: IntersectionObserver | null } =
    { el, opts, observer: null }
  managed.push(item)
  bindObserver(item)
}

function unbind(el: HTMLElement) {
  const idx = managed.findIndex((m) => m.el === el)
  if (idx >= 0) {
    const item = managed[idx]
    if (item.observer) item.observer.disconnect()
    managed.splice(idx, 1)
  }
  // 清理内联样式
  el.style.removeProperty('opacity')
  el.style.removeProperty('transform')
  el.style.removeProperty('will-change')
  el.style.removeProperty('transition')
  el.style.removeProperty('transition-delay')
}

export const vReveal: Directive<HTMLElement, RevealOptions | undefined> = {
  mounted: bind,
  beforeUnmount: unbind,
}
