import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus, { ElMessage } from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

import App from './App.vue'
import router from './router'
import './style.css'
import './styles/tokens.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(ElementPlus)

// 注册所有图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// ===== 全局错误处理：组件渲染错误、未捕获的 Promise、原生 error =====

// 良性错误白名单：这些错误不影响功能，不弹 toast 只 console.debug
// - ResizeObserver loop：ECharts autoresize + Element Plus 在同一帧多次触发尺寸回调，浏览器规范行为
// - Violation（被动事件监听器延迟）：性能告警，非错误
const BENIGN_ERROR_PATTERNS = [
  'ResizeObserver loop completed with undelivered notifications',
  'ResizeObserver loop limit exceeded',
]

function isBenignError(msg: string): boolean {
  return BENIGN_ERROR_PATTERNS.some(p => msg?.includes(p))
}

// Vue 组件渲染/生命周期错误
app.config.errorHandler = (err, _instance, info) => {
  const msg = (err as Error)?.message || '未知错误'
  if (isBenignError(msg)) {
    console.debug('[benign]', info, err)
    return
  }
  console.error('[Vue errorHandler]', info, err)
  ElMessage.error({
    message: `页面渲染异常：${msg}`,
    duration: 4000,
    grouping: true,
  })
}

// 未捕获的 Promise rejection（如 fetch 失败未 try/catch）
window.addEventListener('unhandledrejection', (event) => {
  const msg = event.reason?.message || String(event.reason || '未知错误')
  if (isBenignError(msg)) {
    console.debug('[benign unhandledrejection]', event.reason)
    event.preventDefault?.()
    return
  }
  console.error('[unhandledrejection]', event.reason)
  ElMessage.error({
    message: `请求失败：${msg}`,
    duration: 4000,
    grouping: true,
  })
})

// 同步运行时错误
window.addEventListener('error', (event) => {
  // 资源加载错误（img/script 等）不弹 toast，只 console
  if (event.target && (event.target as HTMLElement).tagName) {
    console.warn('[resource error]', event.target)
    return
  }
  if (isBenignError(event.message)) {
    console.debug('[benign window error]', event.message)
    event.preventDefault?.()
    return
  }
  console.error('[window error]', event.error || event.message)
  ElMessage.error({
    message: `运行时错误：${event.message || '未知错误'}`,
    duration: 4000,
    grouping: true,
  })
}, true)

app.mount('#app')
