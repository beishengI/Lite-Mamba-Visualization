<template>
  <div class="app-shell">
    <!-- 系统平台进入动画（首次加载） -->
    <BootSplash />

    <!-- 路由切换顶部进度条（性能工具） -->
    <TopProgressBar />

    <!-- 颗粒覆盖层：给整页增加"印刷品"质感（编辑/临床美学的关键一环） -->
    <GrainOverlay
      v-if="uiStore.enhanced"
      :intensity="0.1"
      variant="fine"
      :z-index="999"
    />

    <!-- 顶部期刊式刊头 -->
    <header class="masthead">
      <div class="masthead-inner">
        <!-- 左：刊名 + 副标 -->
        <div class="masthead-brand">
          <img
            src="./assets/logo.png"
            alt="湖北医药学院"
            class="masthead-logo"
          />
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

        <!-- 右：刊号式元信息 + UI 增强开关 -->
        <div class="masthead-meta">
          <div class="meta-row">
            <span class="meta-label">版本</span>
            <span class="meta-value mono">v1.0</span>
          </div>
          <div class="meta-row">
            <span class="meta-label">数据集</span>
            <span class="meta-value mono">BraTS-2023-GLI</span>
          </div>
          <div class="meta-row meta-toggle-row">
            <span class="meta-label">UI 增强</span>
            <button
              class="ui-toggle"
              :class="{ 'is-on': uiStore.enhanced }"
              :aria-pressed="uiStore.enhanced"
              :title="
                uiStore.enhanced ? '点击关闭 UI 增强' : '点击开启 UI 增强'
              "
              @click="uiStore.toggle()"
            >
              <span class="ui-toggle-track">
                <span class="ui-toggle-knob" />
              </span>
              <span class="ui-toggle-text mono">{{
                uiStore.enhanced ? "ON" : "OFF"
              }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- 导航：横向发丝分隔，纯文字 + 序号（磁吸效果） -->
      <nav class="masthead-nav">
        <div class="nav-inner">
          <router-link
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            class="nav-item"
            :class="{ active: route.path.startsWith(item.path) }"
            v-magnetic="{ strength: 0.18, range: 60, speed: 280 }"
            v-prefetch
          >
            <span class="nav-no mono">{{ item.no }}</span>
            <span class="nav-label">{{ item.label }}</span>
          </router-link>
        </div>
      </nav>
    </header>

    <!-- 主内容区 -->
    <main class="app-main">
      <!--
        全局路由过渡（统一应用于全部 9 个路由页面）：
        - 包裹在 <router-view> 外层 → 任何路由切换都走同一套过渡
        - 不使用 mode="out-in" → 离场 + 入场完全并行（220ms 总耗时）
        - 只用 opacity + transformY（GPU 合成层，无整页 paint）
        - 任何 view 文件都不需要写自己的 <transition>
      -->
      <router-view v-slot="{ Component, route }">
        <transition name="page" mode="default" :key="route.fullPath">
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

    <!-- 全局悬浮 AI 助手（右下角常驻入口） -->
    <AiAssistantWidget />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from "vue";
import { useRoute } from "vue-router";
import { Top } from "@element-plus/icons-vue";
import TopProgressBar from "./components/primitives/TopProgressBar.vue";
import BootSplash from "./components/primitives/BootSplash.vue";
import GrainOverlay from "./components/primitives/GrainOverlay.vue";
import AiAssistantWidget from "./components/ai/AiAssistantWidget.vue";
import { useUiStore } from "./stores/ui";

const uiStore = useUiStore();
const route = useRoute();

const navItems = [
  { no: "01", path: "/dashboard", label: "实验总览" },
  { no: "02", path: "/viewer3d", label: "影像查看器" },
  { no: "03", path: "/sample-test", label: "在线推理" },
  { no: "04", path: "/ablation", label: "消融实验" },
  { no: "05", path: "/comparison", label: "模型对比" },
  { no: "06", path: "/distribution", label: "分布分析" },
  { no: "07", path: "/inference", label: "推理效率" },
  { no: "08", path: "/export", label: "导出" },
  { no: "09", path: "/showcase", label: "UI 实验室" },
];

// 返回顶部
const showBackTop = ref(false);

function onScroll() {
  showBackTop.value = window.scrollY > 600;
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: "smooth" });
}

onMounted(() => {
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
});
onBeforeUnmount(() => {
  window.removeEventListener("scroll", onScroll);
});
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

/* ---- UI 增强开关 ---- */
.meta-toggle-row {
  padding-top: var(--sp-2);
  margin-top: 4px;
  border-top: 1px solid var(--rule);
  align-items: center;
}

.ui-toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  background: transparent;
  border: 0;
  padding: 0;
  cursor: pointer;
  font-family: inherit;
  color: inherit;
}

.ui-toggle:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
  border-radius: var(--r-soft);
}

.ui-toggle-track {
  position: relative;
  width: 28px;
  height: 14px;
  background: var(--paper-deep);
  border: 1px solid var(--rule-strong);
  border-radius: 7px;
  transition:
    background var(--t-fast),
    border-color var(--t-fast);
}

.ui-toggle.is-on .ui-toggle-track {
  background: var(--accent);
  border-color: var(--accent);
}

.ui-toggle-knob {
  position: absolute;
  top: 1px;
  left: 1px;
  width: 10px;
  height: 10px;
  background: var(--surface);
  border-radius: 50%;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.18);
  transition: transform var(--t-fast) cubic-bezier(0.16, 1, 0.3, 1);
}

.ui-toggle.is-on .ui-toggle-knob {
  transform: translateX(14px);
}

.ui-toggle-text {
  font-size: var(--fs-micro);
  font-weight: 600;
  letter-spacing: var(--ls-meta);
  color: var(--ink-3);
  min-width: 24px;
  text-align: right;
}

.ui-toggle.is-on .ui-toggle-text {
  color: var(--accent);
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

/* 导航项：磁吸效果由 v-magnetic 指令添加 transform */
.nav-item {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  padding: var(--sp-3) var(--sp-4);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--ink-3);
  text-decoration: none;
  white-space: nowrap;
  border-bottom: 2px solid transparent;
  transition:
    color var(--t-fast),
    border-color var(--t-fast),
    background var(--t-fast);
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
  transition: color var(--t-fast);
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

/* 页面切换过渡（轻量级，丝滑无卡顿）
   设计取舍：
   - 不使用 filter: blur()（高斯模糊代价高，触发整页 paint）
   - 不使用 scale()（避免额外的合成层）
   - 不使用 mode="out-in"（离场 + 入场并行，总耗时 220ms）
   - 只用 transform + opacity（GPU 合成层，仅 transform 不重绘）
*/
.page-enter-active {
  transition:
    opacity 220ms cubic-bezier(0.22, 0.61, 0.36, 1),
    transform 220ms cubic-bezier(0.22, 0.61, 0.36, 1);
}

.page-leave-active {
  transition:
    opacity 160ms cubic-bezier(0.4, 0, 0.2, 1),
    transform 160ms cubic-bezier(0.4, 0, 0.2, 1);
}

.page-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.page-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
  .page-enter-active,
  .page-leave-active {
    transition: none;
  }
  .page-enter-from,
  .page-leave-to {
    opacity: 1;
    transform: none;
  }
}

/* ============================================================
   返回顶部按钮
   ============================================================ */
.back-top {
  position: fixed;
  right: var(--sp-5);
  /* 抬高到悬浮 AI 助手入口上方，避免重叠 */
  bottom: calc(var(--sp-8) + 72px);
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
  transition:
    color var(--t-fast),
    border-color var(--t-fast),
    transform var(--t-fast);
  z-index: 100;
}

.back-top:hover {
  color: var(--accent);
  border-color: var(--accent);
  transform: translateY(-2px);
}

.backtop-enter-active,
.backtop-leave-active {
  transition:
    opacity var(--t-fast),
    transform var(--t-fast);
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
