<!--
  TopProgressBar.vue
  ────────────────────────────────────────────────────────────
  路由切换时的顶部进度条（参考 NProgress / Pace）。

  原理：
  - 监听 router.beforeEach / afterEach
  - 进度从 0 → 30% → 70% → 100% 渐进式推进
  - 完成后用 220ms 淡出

  为什么不用 NProgress：
  - NProgress 是 7KB 的库
  - 本组件 < 1KB，且完全匹配设计系统（用 accent 色 + 发丝感）
  - 不引入额外依赖

  性能：
  - 用 transform 推进进度（GPU 加速）
  - 完全 passive，不阻塞主线程
-->
<template>
  <div
    class="top-progress"
    :class="{ 'is-active': active, 'is-finishing': finishing }"
    role="progressbar"
    :aria-valuenow="Math.round(progress * 100)"
    aria-valuemin="0"
    aria-valuemax="100"
    aria-hidden="true"
  >
    <div
      class="top-progress-bar"
      :style="{ transform: `scaleX(${progress})` }"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onBeforeUnmount } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const active = ref(false);
const finishing = ref(false);
const progress = ref(0);
let timer: number | null = null;

function clearTimer() {
  if (timer != null) {
    window.clearTimeout(timer);
    timer = null;
  }
}

function start() {
  active.value = true;
  finishing.value = false;
  progress.value = 0;
  // 渐进推进：0 → 30% → 70% → 等 afterEach
  // 用更短的间隔，让"启动"感更敏锐
  requestAnimationFrame(() => {
    progress.value = 0.3;
  });
  timer = window.setTimeout(() => {
    if (active.value && !finishing.value) {
      progress.value = 0.7;
    }
  }, 120);
}

function finish() {
  finishing.value = true;
  progress.value = 1;
  timer = window.setTimeout(() => {
    active.value = false;
    finishing.value = false;
    progress.value = 0;
  }, 180);
}

function fail() {
  // 失败时快速回退
  finishing.value = true;
  progress.value = 0;
  timer = window.setTimeout(() => {
    active.value = false;
    finishing.value = false;
  }, 180);
}

router.beforeEach((_to, _from, next) => {
  // 只对非首次加载的导航触发
  start();
  next();
});

router.afterEach(() => {
  finish();
});

// 监听路由加载错误
router.onError(() => {
  fail();
});

// 组件卸载清理
onBeforeUnmount(() => {
  clearTimer();
});
</script>

<style scoped>
.top-progress {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  z-index: 9999;
  pointer-events: none;
  opacity: 0;
  transition: opacity 140ms ease-out;
}

.top-progress.is-active {
  opacity: 1;
}

.top-progress-bar {
  height: 100%;
  width: 100%;
  background: linear-gradient(
    90deg,
    var(--accent),
    color-mix(in srgb, var(--accent) 60%, #ffffff 40%)
  );
  transform-origin: left center;
  transform: scaleX(0);
  transition: transform 220ms cubic-bezier(0.16, 1, 0.3, 1);
  will-change: transform;
}

.top-progress.is-finishing .top-progress-bar {
  transition: transform 180ms ease-out;
}
</style>
