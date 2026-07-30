<!--
  ComponentShowcase.vue
  ────────────────────────────────────────────────────────────
  UI 实验室 / 前后对比演示页。

  目的：
  1. 集中演示所有新增的 primitive 组件
  2. 用"优化前 / 优化后"对比块展示改动效果
  3. 作为 reference 给后来者（团队成员 / 答辩评委）

  这是 [展示 ≠ 上线] 的页面：与 Dashboard 互不干扰，
  通过 /showcase 进入，不影响主流程。
-->
<template>
  <div class="showcase">
    <!-- 期刊式页头 -->
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">09</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">UI 实验室</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="交互组件前后对比"
            :char-stagger="36"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          基于 amicro · number-flow · reactbits · radiant-shaders 四大参考，
          针对本项目的编辑/临床审美实现的轻量化增强。
        </p>
      </div>
      <div class="masthead-right">
        <MagneticButton
          tag="button"
          :strength="0.18"
          @click="triggerNumberDemo"
        >
          重新触发数字动画
        </MagneticButton>
      </div>
    </header>

    <!-- 改造清单 -->
    <section v-reveal class="changelog">
      <h2 class="section-title">改造清单</h2>
      <ol class="changelog-list">
        <li>
          <span class="cl-num mono">01</span>
          <div>
            <strong>数字翻牌（AnimatedNumber）</strong>
            <span class="cl-tag">NumberFlow · Vue 移植</span>
            <p>
              基于 CSS 3D 变换实现的位级翻牌效果，应用于 MetricCard 的数据值。
            </p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">02</span>
          <div>
            <strong>滚动揭示（vReveal 指令）</strong>
            <span class="cl-tag">amicro 微交互</span>
            <p>
              IntersectionObserver 触发的淡入上移，已应用到 Dashboard 的 5
              个章节。
            </p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">03</span>
          <div>
            <strong>摘要卡渐进揭示（StaggerReveal）</strong>
            <span class="cl-tag">amicro 编排</span>
            <p>Dashboard 顶部 4 个摘要卡按 80ms 间隔依次浮现。</p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">04</span>
          <div>
            <strong>3D 倾斜卡（TiltCard）</strong>
            <span class="cl-tag">ReactBits</span>
            <p>光标驱动的 3D 倾斜 + 高光斑。下方演示卡可悬停体验。</p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">05</span>
          <div>
            <strong>磁吸按钮（MagneticButton）</strong>
            <span class="cl-tag">ReactBits</span>
            <p>光标靠近时按钮"被磁铁吸引"，纯 transform 位移，零性能损耗。</p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">06</span>
          <div>
            <strong>颗粒覆盖层（GrainOverlay）</strong>
            <span class="cl-tag">Radiant Shaders · 轻量</span>
            <p>SVG feTurbulence 噪声 + multiply 混合，给整页"印刷品"质感。</p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">07</span>
          <div>
            <strong>路由进度条（TopProgressBar）</strong>
            <span class="cl-tag">性能工具</span>
            <p>路由切换时顶部出现一条 2px 渐变进度条，220ms 淡出。</p>
          </div>
        </li>
        <li>
          <span class="cl-num mono">08</span>
          <div>
            <strong>Vite 手动分包</strong>
            <span class="cl-tag">性能优化</span>
            <p>echarts / element-plus / vue 分到独立 chunk，配合路由懒加载。</p>
          </div>
        </li>
      </ol>
    </section>

    <!-- 数字翻牌：前后对比 -->
    <section v-reveal class="compare-block">
      <h2 class="section-title">数字翻牌效果</h2>
      <p class="section-desc">
        灵感：number-flow.barvian.me。点击下方"重新触发"按钮体验翻牌动画。
      </p>

      <div class="compare-grid">
        <div class="compare-col before">
          <header class="compare-head">
            <span class="ch-tag">优化前</span>
            <span class="ch-label">直接 toFixed 突变</span>
          </header>
          <div class="demo-area">
            <div class="number-mock before-num mono">{{ demoFixed }}</div>
            <p class="demo-note">
              数字瞬间切换，无任何过渡。视觉上"跳"了一下。
            </p>
          </div>
        </div>
        <div class="compare-col after">
          <header class="compare-head">
            <span class="ch-tag">优化后</span>
            <span class="ch-label">AnimatedNumber 位级翻牌</span>
          </header>
          <div class="demo-area">
            <div class="number-mock after-num mono">
              <AnimatedNumber
                :value="demoNumber"
                :decimals="4"
                :group="true"
                :duration="700"
              />
            </div>
            <p class="demo-note">
              每位数字按 3D rotateX 翻牌，cubic-bezier 缓动回弹。
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- TiltCard 演示 -->
    <section v-reveal class="compare-block">
      <h2 class="section-title">3D 倾斜卡</h2>
      <p class="section-desc">
        灵感：reactbits.dev TiltCard。光标驱动，悬停查看效果。
      </p>

      <div class="tilt-demo">
        <TiltCard :tilt-max="8" :glare="true" :glare-opacity="0.08">
          <article class="tilt-card-content">
            <span class="tc-eyebrow">实验 · E016</span>
            <h3 class="tc-title">Lite-Mamba</h3>
            <div class="tc-num mono">0.9012</div>
            <p class="tc-desc">TC / WT / ET 三区域综合 Dice 得分</p>
            <div class="tc-foot">
              <span class="tc-tag">FINAL</span>
              <span class="tc-arrow">↗</span>
            </div>
          </article>
        </TiltCard>

        <TiltCard
          :tilt-max="6"
          :glare="true"
          :glare-opacity="0.06"
          :reverse="true"
        >
          <article class="tilt-card-content">
            <span class="tc-eyebrow">实验 · E001</span>
            <h3 class="tc-title">Baseline Mamba</h3>
            <div class="tc-num mono">0.7234</div>
            <p class="tc-desc">基线参考值（未应用任何增强模块）</p>
            <div class="tc-foot">
              <span class="tc-tag ghost">BASELINE</span>
              <span class="tc-arrow">↗</span>
            </div>
          </article>
        </TiltCard>
      </div>
    </section>

    <!-- 渐进式揭示演示 -->
    <section v-reveal class="compare-block">
      <h2 class="section-title">渐进式揭示</h2>
      <p class="section-desc">
        灵感：amicro.vercel.app。页面进入视口时按时间错落浮现。
      </p>

      <StaggerReveal
        :stagger="100"
        :duration="500"
        :initial-delay="0"
        :threshold="0.2"
        class="stagger-demo"
      >
        <article v-for="i in 6" :key="i" class="stagger-item">
          <span class="sd-num mono">0{{ i }}</span>
          <span class="sd-label">{{ staggerLabels[i - 1] }}</span>
        </article>
      </StaggerReveal>

      <button class="reload-btn" @click="reloadStagger">
        <span>↻</span> 重新触发
      </button>
    </section>

    <!-- 颗粒覆盖层演示 -->
    <section v-reveal class="compare-block">
      <h2 class="section-title">颗粒覆盖层</h2>
      <p class="section-desc">
        灵感：radiant-shaders.com。仅作编辑/临床质感的轻量背景纹理。
      </p>

      <div class="grain-demo-row">
        <div class="grain-demo grain-demo-none">
          <span class="gd-label">无颗粒</span>
          <p>纯色背景，冷屏幕感</p>
        </div>
        <div class="grain-demo grain-demo-with">
          <GrainOverlay
            :intensity="0.05"
            variant="paper"
            :fixed="false"
            :z-index="5"
          />
          <span class="gd-label">有颗粒</span>
          <p>"印刷品"质感，暖纸感</p>
        </div>
      </div>
    </section>

    <!-- 性能与可访问性 -->
    <section v-reveal class="compare-block">
      <h2 class="section-title">性能与可访问性</h2>
      <ul class="perf-list">
        <li>
          <span class="perf-num mono">≤ 1KB</span>
          <span
            >每个 primitive 组件压缩后体积（AnimatedNumber / MagneticButton /
            TiltCard）</span
          >
        </li>
        <li>
          <span class="perf-num mono">prefers-reduced-motion</span>
          <span>所有动画在用户偏好下自动禁用</span>
        </li>
        <li>
          <span class="perf-num mono">role="status"</span>
          <span>AnimatedNumber 屏幕阅读器友好，自动播报变化</span>
        </li>
        <li>
          <span class="perf-num mono">IntersectionObserver</span>
          <span>滚动揭示用原生 IO，回调开销极低</span>
        </li>
        <li>
          <span class="perf-num mono">transform / opacity</span>
          <span>所有动画仅用合成层属性，不触发 layout / paint</span>
        </li>
        <li>
          <span class="perf-num mono">手动分包</span>
          <span>ECharts 单独 chunk（~800KB），路由切换按需 fetch</span>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue";
import AnimatedNumber from "../components/primitives/AnimatedNumber.vue";
import TiltCard from "../components/primitives/TiltCard.vue";
import MagneticButton from "../components/primitives/MagneticButton.vue";
import GrainOverlay from "../components/primitives/GrainOverlay.vue";
import StaggerReveal from "../components/primitives/StaggerReveal.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";

/** 数字翻牌演示：模拟一个随时间变化的指标 */
const demoNumber = ref(0.9012);
const demoFixed = ref(demoNumber.value.toFixed(4));

const staggerLabels = [
  "最佳 Dice",
  "最少参数量",
  "最快推理",
  "最佳 HD95",
  "最佳 TC",
  "最少显存",
];

let numberTimer: number | null = null;

function triggerNumberDemo() {
  // 重新触发：从一个相关但不同的数字开始，触发翻牌
  const candidates = [0.9012, 0.8856, 0.9123, 0.8734, 0.9287, 0.8991];
  const start = demoNumber.value;
  const target = candidates[Math.floor(Math.random() * candidates.length)];
  if (target === start) {
    // 加一点扰动
    demoNumber.value = start + (Math.random() > 0.5 ? 0.0023 : -0.0019);
  } else {
    demoNumber.value = target;
  }
  demoFixed.value = demoNumber.value.toFixed(4);
}

/** 渐进式揭示的"重新触发" */
const staggerKey = ref(0);
function reloadStagger() {
  staggerKey.value++;
}

onMounted(() => {
  // 每 4 秒自动变化一次，演示持续触发的翻牌
  numberTimer = window.setInterval(() => {
    const drift = (Math.random() - 0.5) * 0.02;
    demoNumber.value = Math.max(0.5, Math.min(0.99, demoNumber.value + drift));
    demoFixed.value = demoNumber.value.toFixed(4);
  }, 4000);
});

import { onBeforeUnmount } from "vue";
onBeforeUnmount(() => {
  if (numberTimer) window.clearInterval(numberTimer);
});
</script>

<style scoped>
.showcase {
  display: flex;
  flex-direction: column;
  gap: var(--sp-8);
}

/* ---- 复用 Dashboard 风格的页头 ---- */
.page-masthead {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--sp-6);
  padding-bottom: var(--sp-5);
  border-bottom: 1px solid var(--rule);
}

.page-eyebrow {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  font-weight: 500;
  letter-spacing: var(--ls-caps);
  text-transform: uppercase;
  color: var(--ink-4);
  margin-bottom: var(--sp-2);
}

.eyebrow-no {
  color: var(--accent);
  font-weight: 600;
}

.eyebrow-sep {
  color: var(--rule-strong);
}

.page-title {
  font-family: var(--font-display);
  font-size: var(--fs-display);
  font-weight: 600;
  color: var(--ink-1);
  line-height: var(--lh-tight);
  letter-spacing: var(--ls-display);
  margin-bottom: var(--sp-2);
}

.page-deck {
  font-family: var(--font-display);
  font-size: var(--fs-meta);
  font-style: italic;
  color: var(--ink-3);
  line-height: var(--lh-snug);
  max-width: 60ch;
}

.masthead-right {
  flex-shrink: 0;
}

/* ---- 章节标题 ---- */
.section-title {
  font-family: var(--font-display);
  font-size: var(--fs-h1);
  font-weight: 600;
  color: var(--ink-1);
  margin-bottom: var(--sp-2);
  letter-spacing: var(--ls-display);
}

.section-desc {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  margin-bottom: var(--sp-4);
  line-height: var(--lh-snug);
}

/* ---- 改造清单 ---- */
.changelog {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-5) var(--sp-6);
}

.changelog-list {
  list-style: none;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--sp-4) var(--sp-6);
  counter-reset: cl;
}

.changelog-list li {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
  padding: var(--sp-3) 0;
  border-top: 1px solid var(--rule);
}

.changelog-list li:first-child,
.changelog-list li:nth-child(2) {
  border-top: none;
  padding-top: 0;
}

.cl-num {
  font-size: var(--fs-meta);
  color: var(--accent);
  font-weight: 600;
  letter-spacing: var(--ls-meta);
  flex-shrink: 0;
  padding-top: 2px;
  min-width: 24px;
}

.changelog-list strong {
  display: block;
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-1);
  margin-bottom: 4px;
}

.changelog-list p {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  line-height: var(--lh-snug);
}

.cl-tag {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--accent-ink);
  background: var(--accent-soft);
  padding: 1px 6px;
  border-radius: var(--r-soft);
  margin-left: var(--sp-2);
  letter-spacing: var(--ls-meta);
}

/* ---- 前后对比块 ---- */
.compare-block {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-5) var(--sp-6);
}

.compare-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-4);
}

.compare-col {
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  padding: var(--sp-4);
  background: var(--paper);
}

.compare-col.before {
  background: var(--paper-soft);
}

.compare-col.after {
  background: var(--surface);
  border-color: var(--accent-soft);
}

.compare-head {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  margin-bottom: var(--sp-4);
  padding-bottom: var(--sp-2);
  border-bottom: 1px solid var(--rule);
}

.ch-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  font-weight: 600;
  padding: 1px 6px;
  border-radius: var(--r-soft);
  text-transform: uppercase;
  letter-spacing: var(--ls-meta);
}

.compare-col.before .ch-tag {
  background: var(--signal-warn);
  color: #fff;
}

.compare-col.after .ch-tag {
  background: var(--signal-pos);
  color: #fff;
}

.ch-label {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.demo-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--sp-5) var(--sp-3);
  min-height: 140px;
}

.number-mock {
  font-size: 40px;
  font-weight: 500;
  color: var(--ink-1);
  line-height: 1;
  margin-bottom: var(--sp-3);
}

.demo-note {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-4);
  text-align: center;
  line-height: var(--lh-snug);
}

/* ---- TiltCard 演示 ---- */
.tilt-demo {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-5);
  padding: var(--sp-5) 0;
  perspective: 1200px;
}

.tilt-card-content {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  padding: var(--sp-5);
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  /* 保留 tilt 父组件的 transform 空间 */
  transform: translateZ(0);
}

.tc-eyebrow {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
  text-transform: uppercase;
}

.tc-title {
  font-family: var(--font-display);
  font-size: var(--fs-h2);
  font-weight: 600;
  color: var(--ink-1);
  margin: 4px 0;
}

.tc-num {
  font-size: 36px;
  font-weight: 500;
  color: var(--accent);
  line-height: 1;
  margin: var(--sp-2) 0;
  font-variant-numeric: tabular-nums;
}

.tc-desc {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  line-height: var(--lh-snug);
}

.tc-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--sp-3);
  padding-top: var(--sp-2);
  border-top: 1px solid var(--rule);
}

.tc-tag {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  color: var(--accent-ink);
  background: var(--accent-soft);
  padding: 1px 6px;
  border-radius: var(--r-soft);
  letter-spacing: var(--ls-meta);
  font-weight: 600;
}

.tc-tag.ghost {
  background: transparent;
  color: var(--ink-4);
  border: 1px solid var(--rule-strong);
}

.tc-arrow {
  font-size: 18px;
  color: var(--ink-4);
}

/* ---- 渐进式揭示演示 ---- */
.stagger-demo {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--sp-3);
  margin-bottom: var(--sp-4);
}

.stagger-item {
  background: var(--paper);
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  padding: var(--sp-4);
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}

.sd-num {
  font-size: var(--fs-meta);
  color: var(--accent);
  font-weight: 600;
  letter-spacing: var(--ls-meta);
}

.sd-label {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
  font-weight: 500;
}

.reload-btn {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  background: transparent;
  border: 1px solid var(--rule-strong);
  color: var(--ink-2);
  padding: var(--sp-2) var(--sp-3);
  border-radius: var(--r-soft);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  cursor: pointer;
  transition:
    border-color var(--t-fast),
    color var(--t-fast);
}

.reload-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.reload-btn span {
  font-size: 16px;
  display: inline-block;
}

/* ---- 颗粒覆盖层演示 ---- */
.grain-demo-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--sp-4);
}

.grain-demo {
  position: relative;
  height: 180px;
  border: 1px solid var(--rule);
  border-radius: var(--r-soft);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--sp-2);
  overflow: hidden;
}

.grain-demo-none {
  background: var(--paper);
}

.grain-demo-with {
  background: var(--paper-soft);
  /* 自带一份颗粒以保证对比公平 */
  background-image: url("data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.5 0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.05'/%3E%3C/svg%3E");
}

.gd-label {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  font-weight: 600;
  color: var(--ink-2);
}

.grain-demo p {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-4);
}

/* ---- 性能清单 ---- */
.perf-list {
  list-style: none;
  display: flex;
  flex-direction: column;
}

.perf-list li {
  display: flex;
  align-items: center;
  gap: var(--sp-4);
  padding: var(--sp-3) 0;
  border-top: 1px solid var(--rule);
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-2);
}

.perf-list li:first-child {
  border-top: none;
}

.perf-num {
  flex-shrink: 0;
  min-width: 200px;
  color: var(--accent);
  font-weight: 600;
  font-size: var(--fs-meta);
  letter-spacing: var(--ls-meta);
}

/* ---- 响应式 ---- */
@media (max-width: 1024px) {
  .changelog-list,
  .compare-grid,
  .tilt-demo,
  .grain-demo-row,
  .stagger-demo {
    grid-template-columns: 1fr;
  }
  .perf-num {
    min-width: 160px;
  }
}

@media (max-width: 640px) {
  .page-masthead {
    flex-direction: column;
    align-items: flex-start;
  }
  .changelog,
  .compare-block {
    padding: var(--sp-4);
  }
}
</style>
