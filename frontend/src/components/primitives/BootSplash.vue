<!--
  BootSplash.vue
  系统平台进入动画。首次加载时显示。
  - 居中布局：徽章 + 标题 + 副标题 + 进度条
  - 渐次入场：徽章 → 标题字符级 → 副标题 → 进度条
  - 资源就绪或最低 1.6s 后淡出
  - 点击/按任意键可立即跳过
  - prefers-reduced-motion 跳过所有动画
-->
<template>
  <Transition name="boot-splash">
    <div
      v-if="visible"
      class="boot-splash"
      role="dialog"
      aria-label="系统加载"
      @click="dismiss"
    >
      <!-- 装饰网格 -->
      <div class="boot-grid" aria-hidden="true"></div>

      <!-- 装饰细线 -->
      <div class="boot-corner top-left" aria-hidden="true"></div>
      <div class="boot-corner top-right" aria-hidden="true"></div>
      <div class="boot-corner bottom-left" aria-hidden="true"></div>
      <div class="boot-corner bottom-right" aria-hidden="true"></div>

      <!-- 主内容 -->
      <div class="boot-content">
        <!-- 学校徽章 / 序号（替换原 SYSTEM BOOT 文字）-->
        <div class="boot-badge">
          <img
            src="../../assets/logo.png"
            alt="湖北医药学院"
            class="boot-badge-logo"
          />
          <span class="badge-sep">·</span>
          <span class="badge-label">SYSTEM BOOT</span>
        </div>

        <!-- 主标题 -->
        <h1 class="boot-title">
          <span class="boot-title-line">Lite-Mamba</span>
          <span class="boot-title-line boot-title-sub">脑肿瘤分割平台</span>
        </h1>

        <!-- 副标题 -->
        <p class="boot-sub">
          Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation
        </p>

        <!-- 元信息 -->
        <div class="boot-meta">
          <div class="meta-row">
            <span class="meta-key">湖北医药学院</span>
            <span class="meta-sep">·</span>
            <span class="meta-val">LITE-MAMBA Research Group</span>
          </div>
          <div class="meta-row">
            <span class="meta-key">v1.0.0</span>
            <span class="meta-sep">·</span>
            <span class="meta-key">BraTS-2023-GLI</span>
            <span class="meta-sep">·</span>
            <span class="meta-val">16 experiments</span>
          </div>
        </div>

        <!-- 进度条 -->
        <div class="boot-progress" :aria-valuenow="progress" aria-valuemin="0" aria-valuemax="100" role="progressbar">
          <div class="progress-track">
            <div class="progress-bar" :style="{ width: `${progress}%` }"></div>
            <div class="progress-glow" :style="{ left: `${progress}%` }"></div>
          </div>
          <div class="progress-meta">
            <span class="progress-status">{{ statusText }}</span>
            <span class="progress-percent mono">{{ String(Math.round(progress)).padStart(2, '0') }}%</span>
          </div>
        </div>

        <!-- 跳过提示 -->
        <div class="boot-hint">点击任意处跳过</div>
      </div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const visible = ref(true)
const progress = ref(0)
const statusText = ref('加载资源')

// 模拟加载阶段
const phases: Array<{ p: number; text: string; ms: number }> = [
  { p: 12, text: '加载资源', ms: 200 },
  { p: 28, text: '加载模型', ms: 220 },
  { p: 45, text: '加载样式', ms: 200 },
  { p: 64, text: '加载视图', ms: 200 },
  { p: 82, text: '挂载组件', ms: 200 },
  { p: 100, text: '准备就绪', ms: 200 },
]

let dismissed = false

function dismiss() {
  if (dismissed) return
  dismissed = true
  visible.value = false
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape') {
    dismiss()
  }
}

onMounted(() => {
  // 监听任意键
  window.addEventListener('keydown', onKey)

  // 检查是否在 1s 内已加载完（资源很快的情况）
  let elapsed = 0
  const totalMs = phases.reduce((s, p) => s + p.ms, 0)
  const minMs = 1600 // 最低显示时长

  function step(idx: number) {
    if (dismissed) return
    if (idx >= phases.length) {
      // 全部完成
      setTimeout(() => {
        if (!dismissed) dismiss()
      }, 80)
      return
    }
    const phase = phases[idx]
    progress.value = phase.p
    statusText.value = phase.text
    setTimeout(() => step(idx + 1), phase.ms)
  }

  // 启动阶段
  setTimeout(() => step(0), 80)

  // 兜底：1.6s 最低时长
  setTimeout(() => {
    if (progress.value < 100) {
      progress.value = 100
      statusText.value = '准备就绪'
    }
    setTimeout(() => dismiss(), 220)
  }, Math.max(minMs, totalMs + 200))
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
})
</script>

<style scoped>
.boot-splash {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: var(--paper, #f6f3ec);
  display: grid;
  place-items: center;
  cursor: pointer;
  user-select: none;
  overflow: hidden;
}

/* 装饰网格（淡淡的方格底）*/
.boot-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(0, 0, 0, 0.025) 1px, transparent 1px),
    linear-gradient(90deg, rgba(0, 0, 0, 0.025) 1px, transparent 1px);
  background-size: 24px 24px;
  mask-image: radial-gradient(ellipse at center, black 0%, transparent 70%);
  -webkit-mask-image: radial-gradient(ellipse at center, black 0%, transparent 70%);
  animation: grid-shift 8s linear infinite;
  pointer-events: none;
}

@keyframes grid-shift {
  from { background-position: 0 0; }
  to { background-position: 24px 24px; }
}

/* 四角装饰细线 */
.boot-corner {
  position: absolute;
  width: 32px;
  height: 32px;
  border-color: var(--accent, #0c5e57);
  border-style: solid;
  opacity: 0.5;
}
.top-left { top: 32px; left: 32px; border-width: 1px 0 0 1px; }
.top-right { top: 32px; right: 32px; border-width: 1px 1px 0 0; }
.bottom-left { bottom: 32px; left: 32px; border-width: 0 0 1px 1px; }
.bottom-right { bottom: 32px; right: 32px; border-width: 0 1px 1px 0; }

/* 主容器 */
.boot-content {
  position: relative;
  text-align: center;
  max-width: 720px;
  padding: 32px;
}

/* 徽章 */
.boot-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  letter-spacing: 0.1em;
  color: var(--accent, #0c5e57);
  margin-bottom: 28px;
  animation: fade-in-up 600ms cubic-bezier(0.16, 1, 0.3, 1) 100ms both;
}
.boot-badge-logo {
  height: 28px;
  width: auto;
  object-fit: contain;
  filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.04));
}
.badge-sep { color: var(--ink-4); }
.badge-label { font-weight: 500; }

/* 主标题 */
.boot-title {
  font-family: var(--font-display);
  font-size: clamp(40px, 6vw, 64px);
  font-weight: 600;
  line-height: 1.1;
  margin: 0 0 16px;
  color: var(--ink-1);
  letter-spacing: -0.01em;
}
.boot-title-line {
  display: block;
  animation: title-rise 800ms cubic-bezier(0.16, 1, 0.3, 1) both;
}
.boot-title-line:nth-child(1) { animation-delay: 200ms; }
.boot-title-line:nth-child(2) {
  animation-delay: 320ms;
  color: var(--accent, #0c5e57);
  font-size: 0.6em;
  margin-top: 4px;
  font-weight: 500;
}

@keyframes title-rise {
  from { opacity: 0; transform: translateY(24px); filter: blur(8px); }
  to   { opacity: 1; transform: translateY(0); filter: blur(0); }
}

/* 副标题 */
.boot-sub {
  font-family: var(--font-body);
  font-size: 14px;
  font-style: italic;
  color: var(--ink-3);
  margin: 0 0 32px;
  letter-spacing: 0.01em;
  animation: fade-in-up 700ms cubic-bezier(0.16, 1, 0.3, 1) 480ms both;
}

/* 元信息 */
.boot-meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 32px;
  font-size: 12px;
  color: var(--ink-2);
  animation: fade-in-up 700ms cubic-bezier(0.16, 1, 0.3, 1) 580ms both;
}
.meta-row {
  display: flex;
  justify-content: center;
  gap: 8px;
  font-family: var(--font-mono);
}
.meta-key { font-weight: 500; color: var(--ink-2); }
.meta-val { color: var(--ink-3); }
.meta-sep { color: var(--ink-4); }

/* 进度条 */
.boot-progress {
  max-width: 360px;
  margin: 0 auto 24px;
  animation: fade-in-up 700ms cubic-bezier(0.16, 1, 0.3, 1) 700ms both;
}
.progress-track {
  position: relative;
  height: 2px;
  background: var(--rule, rgba(0, 0, 0, 0.08));
  border-radius: 1px;
  overflow: visible;
}
.progress-bar {
  height: 100%;
  background: linear-gradient(
    90deg,
    var(--accent, #0c5e57) 0%,
    var(--accent-deep, #064c46) 100%
  );
  border-radius: 1px;
  transition: width 200ms cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: 0 0 6px rgba(12, 94, 87, 0.3);
}
.progress-glow {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent, #0c5e57);
  box-shadow: 0 0 12px var(--accent, #0c5e57), 0 0 24px rgba(12, 94, 87, 0.3);
  transition: left 200ms cubic-bezier(0.16, 1, 0.3, 1);
  pointer-events: none;
}
.progress-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--ink-3);
}
.progress-status { letter-spacing: 0.05em; }
.progress-percent { color: var(--accent, #0c5e57); font-weight: 500; }

/* 跳过提示 */
.boot-hint {
  font-size: 11px;
  color: var(--ink-4);
  letter-spacing: 0.1em;
  font-family: var(--font-mono);
  animation: fade-in-up 600ms cubic-bezier(0.16, 1, 0.3, 1) 900ms both;
}

/* 通用入场 */
@keyframes fade-in-up {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* 退场 */
.boot-splash-leave-active {
  transition:
    opacity 600ms cubic-bezier(0.4, 0, 0.6, 1),
    transform 600ms cubic-bezier(0.4, 0, 0.6, 1);
}
.boot-splash-leave-to {
  opacity: 0;
  transform: scale(1.02);
  filter: blur(8px);
}

/* 减少动效偏好 */
@media (prefers-reduced-motion: reduce) {
  .boot-grid,
  .boot-badge,
  .boot-title-line,
  .boot-sub,
  .boot-meta,
  .boot-progress,
  .boot-hint {
    animation: none !important;
  }
  .boot-splash-leave-active {
    transition: opacity 200ms linear;
    transform: none;
  }
}
</style>
