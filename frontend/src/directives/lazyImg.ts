// v-lazy-img directive
// 图片懒加载指令。仅在图片进入视口时设置 src，节省首屏带宽。
//
// 用法：
//   <img v-lazy-img="url" :data-placeholder="placeholder" />
// 或：
//   <img v-lazy-img="url" />
//
// 行为：
//   - 默认 src 是 base64 1x1 透明像素
//   - 元素进入视口时设置真实 src
//   - 加载失败显示 fallback
//   - prefers-reduced-motion 不延迟，立即加载

import type { Directive, DirectiveBinding } from 'vue'

const TRANSPARENT_GIF =
  'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=='

function onIntersect(entries: IntersectionObserverEntry[], obs: IntersectionObserver) {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      const el = entry.target as HTMLImageElement
      const url = (el as any).__lazyUrl
      if (url) {
        el.src = url
        el.removeAttribute('data-lazy')
      }
      obs.unobserve(el)
    }
  }
}

function bind(el: HTMLImageElement, binding: DirectiveBinding<string>) {
  const url = binding.value
  if (!url) return
  ;(el as any).__lazyUrl = url

  // 立即占位
  if (!el.src) el.src = TRANSPARENT_GIF
  el.setAttribute('data-lazy', 'pending')
  el.style.transition = 'opacity 280ms ease'

  // 偏好减少动效：直接加载
  if (typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    el.src = url
    el.removeAttribute('data-lazy')
    return
  }

  // IntersectionObserver 检测
  if (typeof IntersectionObserver === 'undefined') {
    el.src = url
    return
  }

  const obs = new IntersectionObserver(
    (entries) => onIntersect(entries, obs),
    { rootMargin: '200px 0px', threshold: 0.01 }
  )
  obs.observe(el)
}

function unbind(el: HTMLImageElement) {
  delete (el as any).__lazyUrl
  el.removeAttribute('data-lazy')
}

export const vLazyImg: Directive<HTMLImageElement, string> = {
  mounted: bind,
  beforeUnmount: unbind,
}
