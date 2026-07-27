<template>
  <div class="app-shell">
    <!-- 顶部期刊式刊头 -->
    <header class="masthead">
      <div class="masthead-inner">
        <!-- 左：刊名 + 副标 -->
        <div class="masthead-brand">
          <img src="./assets/logo.png" alt="湖北医药学院" class="masthead-logo" />
          <div class="masthead-titles">
            <div class="masthead-kicker">
              <span class="kicker-org">湖北医药学院</span>
              <span class="kicker-sep">·</span>
              <span class="kicker-paper">Lite-Mamba</span>
            </div>
            <h1 class="masthead-title">Lite-Mamba 脑肿瘤分割平台</h1>
            <p class="masthead-sub">
              Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation
            </p>
          </div>
        </div>

        <!-- 右：刊号式元信息 -->
        <div class="masthead-meta">
          <div class="meta-row">
            <span class="meta-label">版本</span>
            <span class="meta-value mono">v1.0</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">数据集</span>
            <span class="meta-value mono">BraTS-2023-GLI</span>
          </div>
        </div>
      </div>

      <!-- 导航：横向发丝分隔，纯文字 + 序号 -->
      <nav class="masthead-nav">
        <div class="nav-inner">
          <router-link
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            class="nav-item"
            :class="{ active: route.path === item.path }"
          >
            <span class="nav-no mono">{{ item.no }}</span>
            <span class="nav-label">{{ item.label }}</span>
          </router-link>
        </div>
      </nav>
    </header>

    <!-- 主内容区 -->
    <main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="page" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>

    <!-- 页脚：期刊式版权条 -->
    <footer class="app-footer">
      <div class="footer-inner">
        <span class="footer-text">
          湖北医药学院 · Lite-Mamba Research Group
        </span>
        <span class="footer-sep">·</span>
        <span class="footer-text mono">
          Lightweight Mamba for Multimodal MRI Brain Tumor Segmentation
        </span>
        <span class="footer-sep">·</span>
        <span class="footer-text mono">© 2026</span>
      </div>
    </footer>

    <!-- 返回顶部按钮（滚动超过 600px 才显示） -->
    <transition name="backtop">
      <button
        v-show="showBackTop"
        class="back-top"
        @click="scrollToTop"
        aria-label="返回顶部"
      >
        <el-icon :size="16"><Top /></el-icon>
      </button>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { Top } from '@element-plus/icons-vue'

const route = useRoute()

const navItems = [
  { no: '01', path: '/dashboard',    label: '实验总览' },
  { no: '02', path: '/viewer3d',     label: '影像查看器' },
  { no: '03', path: '/sample-test',  label: '在线推理' },
  { no: '04', path: '/ablation',     label: '消融实验' },
  { no: '05', path: '/comparison',   label: '模型对比' },
  { no: '06', path: '/distribution', label: '分布分析' },
  { no: '07', path: '/inference',    label: '推理效率' },
  { no: '08', path: '/export',       label: '导出' },
]

// 返回顶部
const showBackTop = ref(false)

function onScroll() {
  showBackTop.value = window.scrollY > 600
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
})
</script>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background: var(--paper);
}

/* ============================================================
   顶部刊头
   ============================================================ */
.masthead {
  background: var(--surface);
  border-bottom: 1px solid var(--rule);
}

.masthead-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--sp-5) var(--sp-8);
  gap: var(--sp-6);
}

.masthead-brand {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
}

.masthead-logo {
  height: 44px;
  width: auto;
  object-fit: contain;
  flex-shrink: 0;
}

.masthead-titles {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.masthead-kicker {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  display: flex;
  align-items: center;
  gap: var(--sp-2);
}

.kicker-sep {
  color: var(--rule-strong);
}

.kicker-paper {
  color: var(--accent);
}

.masthead-title {
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 600;
  color: var(--ink-1);
  line-height: 1.2;
  letter-spacing: var(--ls-display);
}

.masthead-sub {
  font-family: var(--font-display);
  font-style: italic;
  font-size: var(--fs-micro);
  color: var(--ink-4);
  font-weight: 400;
  letter-spacing: 0.01em;
}

/* 元信息列 */
.masthead-meta {
  display: flex;
  flex-direction: column;
  gap: 4px;
  text-align: right;
  border-left: 1px solid var(--rule);
  padding-left: var(--sp-5);
}

.meta-row {
  display: flex;
  align-items: baseline;
  justify-content: flex-end;
  gap: var(--sp-2);
  font-size: var(--fs-micro);
}

.meta-label {
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
  text-transform: uppercase;
}

.meta-value {
  color: var(--ink-2);
  font-weight: 500;
}

/* ============================================================
   导航条
   ============================================================ */
.masthead-nav {
  border-top: 1px solid var(--rule);
  background: var(--surface);
}

.nav-inner {
  display: flex;
  align-items: stretch;
  padding: 0 var(--sp-8);
  overflow-x: auto;
  scrollbar-width: none;
}

.nav-inner::-webkit-scrollbar {
  display: none;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-3) var(--sp-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--ink-3);
  text-decoration: none;
  border-bottom: 2px solid transparent;
  white-space: nowrap;
  transition: color var(--t-fast), border-color var(--t-fast), background var(--t-fast);
}

.nav-item:hover {
  color: var(--ink-1);
  background: var(--paper-soft);
}

.nav-item.active {
  color: var(--accent);
  border-bottom-color: var(--accent);
}

.nav-no {
  font-size: var(--fs-micro);
  color: var(--ink-5);
  font-weight: 400;
  letter-spacing: var(--ls-meta);
}

.nav-item.active .nav-no {
  color: var(--accent);
}

/* ============================================================
   主内容区
   ============================================================ */
.app-main {
  flex: 1;
  padding: var(--sp-6) var(--sp-8);
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  box-sizing: border-box;
}

/* 页面切换过渡 */
.page-enter-active,
.page-leave-active {
  transition: opacity var(--t-med), transform var(--t-med);
}

.page-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.page-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

/* ============================================================
   返回顶部按钮
   ============================================================ */
.back-top {
  position: fixed;
  right: var(--sp-5);
  bottom: var(--sp-8);
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface);
  border: 1px solid var(--rule-strong);
  border-radius: var(--r-pill);
  color: var(--ink-2);
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: color var(--t-fast), border-color var(--t-fast), transform var(--t-fast);
  z-index: 100;
}

.back-top:hover {
  color: var(--accent);
  border-color: var(--accent);
  transform: translateY(-2px);
}

.backtop-enter-active,
.backtop-leave-active {
  transition: opacity var(--t-fast), transform var(--t-fast);
}

.backtop-enter-from,
.backtop-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

/* ============================================================
   页脚
   ============================================================ */
.app-footer {
  border-top: 1px solid var(--rule);
  background: var(--surface);
  padding: var(--sp-3) var(--sp-8);
}

.footer-inner {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: var(--sp-2);
  font-size: var(--fs-micro);
  color: var(--ink-4);
}

.footer-text {
  letter-spacing: var(--ls-meta);
}

.footer-sep {
  color: var(--rule-strong);
}

/* ============================================================
   响应式
   ============================================================ */
@media (max-width: 1024px) {
  .masthead-inner,
  .nav-inner,
  .app-main,
  .app-footer {
    padding-left: var(--sp-5);
    padding-right: var(--sp-5);
  }
  .masthead-meta {
    display: none;
  }
}

@media (max-width: 640px) {
  .masthead-inner {
    padding: var(--sp-4);
  }
  .masthead-title {
    font-size: 18px;
  }
  .masthead-sub {
    display: none;
  }
  .app-main {
    padding: var(--sp-4);
  }
}
</style>
