// v-magnetic directive
// 让任何 DOM 元素在被光标靠近时"被吸引"轻微位移。
// 不改变 DOM 结构、不影响 click / keyboard 事件。
//
// 用法：
//   <router-link v-magnetic="{ strength: 0.2, range: 60 }" to="...">
//     ...
//   </router-link>
//
//   <button v-magnetic="{ strength: 0.3, range: 80 }">...</button>
//
// 选项：
//   - strength: 位移强度 0-1（默认 0.25）
//   - speed: 回弹过渡 ms（默认 350）
//   - range: 影响半径 px（默认 80）
//
// 设计意图：
//   与 MagneticButton 不同，v-magnetic 是"无侵入"的——直接修饰元素。
//   适用于：导航链接、卡片、其他已有交互的元素。

import type { Directive, DirectiveBinding } from 'vue'

interface MagneticOptions {
  strength?: number
  speed?: number
  range?: number
}

const DEFAULTS: Required<MagneticOptions> = {
  strength: 0.25,
  speed: 350,
  range: 80,
}

function onEnter(this: HTMLElement) {
  ;(this as any).__magneticActive = true
}

function onLeave(this: HTMLElement) {
  const el = this as HTMLElement & { __magneticActive?: boolean }
  el.__magneticActive = false
  el.style.transform = 'translate(0, 0)'
}

function onMove(this: HTMLElement, e: PointerEvent) {
  const el = this as HTMLElement & {
    __magneticActive?: boolean
    __magneticOptions?: Required<MagneticOptions>
  }
  if (!el.__magneticActive) return
  const opts = el.__magneticOptions ?? DEFAULTS
  const rect = el.getBoundingClientRect()
  const cx = e.clientX - (rect.left + rect.width / 2)
  const cy = e.clientY - (rect.top + rect.height / 2)
  const dist = Math.hypot(cx, cy)
  const range = Math.max(rect.width, rect.height) / 2 + opts.range
  const factor = Math.max(0, 1 - dist / range)
  const maxX = rect.width * opts.strength
  const maxY = rect.height * opts.strength
  const ox = (cx / Math.max(dist, 1)) * Math.min(maxX, Math.abs(cx)) * factor
  const oy = (cy / Math.max(dist, 1)) * Math.min(maxY, Math.abs(cy)) * factor
  el.style.transform = `translate(${ox}px, ${oy}px)`
}

function bind(el: HTMLElement, binding: DirectiveBinding<MagneticOptions | undefined>) {
  const opts: Required<MagneticOptions> = { ...DEFAULTS, ...(binding.value ?? {}) }
  ;(el as any).__magneticOptions = opts
  el.style.transition = `transform ${opts.speed}ms cubic-bezier(0.16, 1, 0.3, 1)`
  el.style.willChange = 'transform'
  el.addEventListener('pointerenter', onEnter)
  el.addEventListener('pointerleave', onLeave)
  el.addEventListener('pointermove', onMove)
}

function unbind(el: HTMLElement) {
  el.removeEventListener('pointerenter', onEnter)
  el.removeEventListener('pointerleave', onLeave)
  el.removeEventListener('pointermove', onMove)
  delete (el as any).__magneticActive
  delete (el as any).__magneticOptions
  el.style.transform = ''
  el.style.transition = ''
  el.style.willChange = ''
}

export const vMagnetic: Directive<HTMLElement, MagneticOptions | undefined> = {
  mounted: bind,
  beforeUnmount: unbind,
}
