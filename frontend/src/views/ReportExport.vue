<template>
  <div class="export">
    <header class="page-masthead">
      <div class="masthead-left">
        <div class="page-eyebrow">
          <span class="eyebrow-no mono">08</span>
          <span class="eyebrow-sep">·</span>
          <span class="eyebrow-label">导出</span>
        </div>
        <h1 class="page-title">
          <KineticTitle
            text="实验数据导出"
            :char-stagger="40"
            :duration="600"
            :start-delay="200"
          />
        </h1>
        <p class="page-deck">
          支持将所选实验的指标与图表导出为 CSV / LaTeX / Markdown / PDF
          多种格式，便于论文撰写、归档与分享。
        </p>
      </div>
    </header>

    <section class="article-sections">
      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">01</span>
          <div class="section-titles">
            <h2 class="section-title">选择要导出的实验</h2>
            <p class="section-desc">在下方选择器中勾选目标实验（支持多选）</p>
          </div>
        </header>
        <div class="section-body">
          <ExperimentSelector />
        </div>
      </article>

      <article v-reveal class="section">
        <header class="section-head">
          <span class="section-no mono">02</span>
          <div class="section-titles">
            <h2 class="section-title">选择导出格式</h2>
            <p class="section-desc">
              四种格式分别适用于数据分析、论文撰写、报告分享与图表归档
            </p>
          </div>
        </header>
        <div class="section-body">
          <StaggerReveal
            v-if="uiStore.enhanced"
            :stagger="100"
            :duration="550"
            :initial-delay="80"
            :threshold="0.1"
            tag="div"
            class="export-grid"
            from="bottom"
          >
            <TiltCard
              v-for="card in exportCards"
              :key="card.no"
              :tilt-max="5"
              :scale="1.01"
              :glare="true"
              class="tilt-wrap"
            >
              <article class="export-card">
                <header class="card-head">
                  <span class="card-no mono">{{ card.no }}</span>
                  <span class="card-format mono">{{ card.format }}</span>
                </header>
                <h3 class="card-title">
                  {{ card.title }}
                  <span v-if="card.value !== null" class="card-extra mono">
                    <AnimatedNumber
                      v-if="uiStore.enhanced && typeof card.value === 'number'"
                      :value="card.value"
                      :decimals="card.decimals ?? 0"
                      :duration="900"
                      :group="false"
                      :aria-label="card.title"
                    />
                    <template v-else>{{ card.valueText }}</template>
                  </span>
                </h3>
                <p class="card-desc">{{ card.desc }}</p>
                <dl class="card-meta">
                  <div v-for="meta in card.meta" :key="meta.k">
                    <dt>{{ meta.k }}</dt>
                    <dd>{{ meta.v }}</dd>
                  </div>
                </dl>
                <MagneticButton
                  :strength="0.2"
                  :range="60"
                  class="card-action"
                  :class="[
                    card.actionKind === 'primary'
                      ? 'magnetic-button--primary'
                      : 'magnetic-button--secondary',
                    {
                      'is-loading': card.loading.value,
                      'is-disabled': store.selectedIds.length === 0,
                    },
                  ]"
                  @click="card.onClick"
                >
                  <span class="magnetic-inner mono">{{
                    card.loading.value ? card.loadingText : card.actionLabel
                  }}</span>
                </MagneticButton>
              </article>
            </TiltCard>
            <!-- 第五张：图表图像（无下载） -->
            <TiltCard
              :tilt-max="5"
              :scale="1.01"
              :glare="true"
              class="tilt-wrap"
            >
              <article class="export-card card-hint-card">
                <header class="card-head">
                  <span class="card-no mono">E</span>
                  <span class="card-format mono">SVG / PNG</span>
                </header>
                <h3 class="card-title">图表图像</h3>
                <p class="card-desc">
                  使用 ECharts 内置工具栏直接导出任意图表为 SVG 或 PNG 格式。
                </p>
                <dl class="card-meta">
                  <div>
                    <dt>用途</dt>
                    <dd>图表归档 / PPT</dd>
                  </div>
                  <div>
                    <dt>方式</dt>
                    <dd>悬停图表 → 工具栏 → 保存</dd>
                  </div>
                </dl>
                <span class="card-hint">在任意 ECharts 图表上悬停即可</span>
              </article>
            </TiltCard>
          </StaggerReveal>
          <!-- 关闭 UI 增强：直接渲染静态版本 -->
          <div v-else class="export-grid">
            <article
              v-for="card in exportCardsStatic"
              :key="card.no"
              class="export-card"
            >
              <header class="card-head">
                <span class="card-no mono">{{ card.no }}</span>
                <span class="card-format mono">{{ card.format }}</span>
              </header>
              <h3 class="card-title">{{ card.title }}</h3>
              <p class="card-desc">{{ card.desc }}</p>
              <dl class="card-meta">
                <div v-for="meta in card.meta" :key="meta.k">
                  <dt>{{ meta.k }}</dt>
                  <dd>{{ meta.v }}</dd>
                </div>
              </dl>
              <MagneticButton
                class="card-action magnetic-cta"
                :class="{ 'is-primary': card.actionKind === 'primary' }"
                :loading="card.loading.value"
                :disabled="store.selectedIds.length === 0"
                :strength="0.3"
                :range="60"
                @click="card.onClick"
              >
                {{ card.loading.value ? card.loadingText : card.actionLabel }}
              </MagneticButton>
            </article>
            <article class="export-card card-hint-card">
              <header class="card-head">
                <span class="card-no mono">E</span>
                <span class="card-format mono">SVG / PNG</span>
              </header>
              <h3 class="card-title">图表图像</h3>
              <p class="card-desc">
                使用 ECharts 内置工具栏直接导出任意图表为 SVG 或 PNG 格式。
              </p>
              <dl class="card-meta">
                <div>
                  <dt>用途</dt>
                  <dd>图表归档 / PPT</dd>
                </div>
                <div>
                  <dt>方式</dt>
                  <dd>悬停图表 → 工具栏 → 保存</dd>
                </div>
              </dl>
              <span class="card-hint">在任意 ECharts 图表上悬停即可</span>
            </article>
          </div>
        </div>
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from "vue";
import { ElMessage } from "element-plus";
import { useExperimentStore } from "../stores/experiment";
import { useUiStore } from "../stores/ui";
import {
  exportCSV,
  exportLaTeX,
  exportMarkdown,
  exportPDF,
} from "../api/export";
import ExperimentSelector from "../components/common/ExperimentSelector.vue";
import StaggerReveal from "../components/primitives/StaggerReveal.vue";
import TiltCard from "../components/primitives/TiltCard.vue";
import MagneticButton from "../components/primitives/MagneticButton.vue";
import AnimatedNumber from "../components/primitives/AnimatedNumber.vue";
import KineticTitle from "../components/primitives/KineticTitle.vue";

const store = useExperimentStore();
const uiStore = useUiStore();
const csvLoading = ref(false);
const latexLoading = ref(false);
const mdLoading = ref(false);
const pdfLoading = ref(false);

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

async function handleCSVExport() {
  if (store.selectedIds.length === 0) return;
  csvLoading.value = true;
  try {
    const blob = await exportCSV(store.selectedIds);
    downloadBlob(blob, "experiments.csv");
    ElMessage.success({
      message: "CSV 已下载",
      duration: 2000,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error("CSV 导出失败：" + (e?.message || ""));
  } finally {
    csvLoading.value = false;
  }
}

async function handleLaTeXExport() {
  if (store.selectedIds.length === 0) return;
  latexLoading.value = true;
  try {
    const content = await exportLaTeX(store.selectedIds);
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    downloadBlob(blob, "experiments.tex");
    ElMessage.success({
      message: "LaTeX 已下载",
      duration: 2000,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error("LaTeX 导出失败：" + (e?.message || ""));
  } finally {
    latexLoading.value = false;
  }
}

async function handleMarkdownExport() {
  if (store.selectedIds.length === 0) return;
  mdLoading.value = true;
  try {
    const blob = await exportMarkdown(store.selectedIds);
    downloadBlob(blob, "experiment-report.md");
    ElMessage.success({
      message: "Markdown 报告已下载",
      duration: 2000,
      grouping: true,
    });
  } catch (e: any) {
    ElMessage.error("Markdown 导出失败：" + (e?.message || ""));
  } finally {
    mdLoading.value = false;
  }
}

async function handlePDFExport() {
  if (store.selectedIds.length === 0) return;
  pdfLoading.value = true;
  try {
    const blob = await exportPDF(store.selectedIds);
    downloadBlob(blob, "experiment-report.pdf");
    ElMessage.success({
      message: "PDF 报告已下载",
      duration: 2000,
      grouping: true,
    });
  } catch (e: any) {
    const detail = e?.response?.data?.detail || e?.message || "";
    ElMessage.error("PDF 导出失败：" + detail);
  } finally {
    pdfLoading.value = false;
  }
}

/** 4 张主下载卡的统一描述（同时给 UI 增强版和静态版用） */
const exportCards = computed(() => [
  {
    no: "A",
    format: "CSV",
    title: "表格数据",
    desc: "导出实验指标数据为 CSV 格式，可使用 Excel / Pandas 直接打开分析。",
    value: store.selectedIds.length,
    valueText: `${store.selectedIds.length} 项`,
    decimals: 0,
    meta: [
      { k: "用途", v: "数据分析 / 二次处理" },
      { k: "工具", v: "Excel · Pandas · R" },
    ],
    actionLabel: "下载 CSV",
    loadingText: "下载中…",
    loading: csvLoading,
    actionKind: "primary" as const,
    onClick: handleCSVExport,
  },
  {
    no: "B",
    format: ".tex",
    title: "LaTeX 表格",
    desc: "导出为 .tex 格式的论文表格，可直接插入 Overleaf 或 LaTeX 源文件。",
    value: null,
    valueText: "",
    decimals: 0,
    meta: [
      { k: "用途", v: "论文撰写" },
      { k: "工具", v: "Overleaf · TeX Live" },
    ],
    actionLabel: "下载 LaTeX",
    loadingText: "下载中…",
    loading: latexLoading,
    actionKind: "secondary" as const,
    onClick: handleLaTeXExport,
  },
  {
    no: "C",
    format: ".md",
    title: "Markdown 报告",
    desc: "完整章节式 Markdown 报告，含摘要、对比表、复杂度分析，可一键转 Word / HTML。",
    value: null,
    valueText: "",
    decimals: 0,
    meta: [
      { k: "用途", v: "报告分享 / 归档" },
      { k: "工具", v: "Typora · VS Code · Pandoc" },
    ],
    actionLabel: "下载 Markdown",
    loadingText: "生成中…",
    loading: mdLoading,
    actionKind: "secondary" as const,
    onClick: handleMarkdownExport,
  },
  {
    no: "D",
    format: ".pdf",
    title: "PDF 报告",
    desc: "排版精美的 PDF 报告，含摘要、对比表与页脚，适合直接打印或邮件附件。",
    value: null,
    valueText: "",
    decimals: 0,
    meta: [
      { k: "用途", v: "打印 / 邮件分享" },
      { k: "引擎", v: "WeasyPrint · ReportLab" },
    ],
    actionLabel: "下载 PDF",
    loadingText: "渲染中…",
    loading: pdfLoading,
    actionKind: "secondary" as const,
    onClick: handlePDFExport,
  },
]);

/** 静态版（UI 增强关闭时使用） */
const exportCardsStatic = computed(() =>
  exportCards.value.map((c) => ({ ...c })),
);
</script>

<style scoped>
.export {
  display: flex;
  flex-direction: column;
  gap: var(--sp-6);
}

.page-masthead {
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

.article-sections {
  display: flex;
  flex-direction: column;
}

.section {
  border-top: 1px solid var(--rule);
  padding: var(--sp-5) 0;
}

.section:first-child {
  border-top: none;
  padding-top: 0;
}

.section-head {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-4);
}

.section-no {
  font-family: var(--font-mono);
  font-size: var(--fs-meta);
  font-weight: 500;
  color: var(--accent);
  letter-spacing: var(--ls-meta);
  flex-shrink: 0;
  padding-top: 2px;
  min-width: 32px;
}

.section-titles {
  flex: 1;
  min-width: 0;
}

.section-title {
  font-family: var(--font-display);
  font-size: var(--fs-h1);
  font-weight: 600;
  color: var(--ink-1);
  line-height: var(--lh-tight);
  letter-spacing: var(--ls-display);
  margin-bottom: 2px;
}

.section-desc {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  line-height: var(--lh-snug);
}

.section-body {
  padding: var(--sp-4) 0 0 calc(32px + var(--sp-4));
}

/* 导出卡片网格：2x2 + 1 居中 */
.export-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--sp-4);
}

/* 第 5 张 hint 卡片跨两列居中显示 */
.export-grid .card-hint-card {
  grid-column: 1 / -1;
}

.export-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: var(--r-subtle);
  padding: var(--sp-5);
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
  transition:
    border-color var(--t-fast),
    background var(--t-fast);
}

.export-card:hover {
  border-color: var(--accent);
  background: var(--accent-soft);
}

/* TiltCard wrapper：让卡片在 grid 中保持完整高度 */
.tilt-wrap {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.tilt-wrap :deep(.tilt-card) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.tilt-wrap :deep(.tilt-content) {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.tilt-wrap :deep(.export-card) {
  flex: 1;
}

/* 标题旁的数字徽章（AnimatedNumber 容器） */
.card-extra {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  margin-left: var(--sp-2);
  padding: 1px 8px;
  background: var(--accent-soft);
  color: var(--accent);
  border-radius: var(--r-pill);
  font-size: var(--fs-meta);
  font-weight: 600;
  vertical-align: middle;
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: var(--sp-3);
  border-bottom: 1px solid var(--rule);
}

.card-no {
  font-family: var(--font-mono);
  font-size: var(--fs-h2);
  font-weight: 500;
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
}

.card-format {
  font-family: var(--font-mono);
  font-size: var(--fs-micro);
  font-weight: 600;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 2px 8px;
  border-radius: var(--r-subtle);
  letter-spacing: var(--ls-meta);
}

.card-title {
  font-family: var(--font-display);
  font-size: var(--fs-h2);
  font-weight: 600;
  color: var(--ink-1);
  line-height: var(--lh-tight);
}

.card-desc {
  font-family: var(--font-body);
  font-size: var(--fs-meta);
  color: var(--ink-3);
  line-height: var(--lh-normal);
  flex: 1;
}

.card-meta {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  margin: 0;
  padding-top: var(--sp-2);
  border-top: 1px solid var(--rule);
}

.card-meta div {
  display: flex;
  align-items: baseline;
  gap: var(--sp-2);
  font-size: var(--fs-micro);
}

.card-meta dt {
  font-family: var(--font-body);
  color: var(--ink-4);
  letter-spacing: var(--ls-meta);
  text-transform: uppercase;
  min-width: 40px;
}

.card-meta dd {
  margin: 0;
  color: var(--ink-2);
  font-family: var(--font-mono);
}

.card-action {
  margin-top: var(--sp-2);
  align-self: flex-start;
}

/* MagneticButton 变体（在卡片内的紧凑变体） */
.card-action.magnetic-button {
  font-size: var(--fs-meta);
  letter-spacing: var(--ls-meta);
  padding: 6px 14px;
  margin-top: var(--sp-2);
  align-self: flex-start;
}

.card-action.magnetic-button--primary {
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}

.card-action.magnetic-button--primary:hover {
  background: var(--accent-deep);
  border-color: var(--accent-deep);
  color: #fff;
}

.card-action.is-loading,
.card-action.is-disabled {
  opacity: 0.5;
  cursor: not-allowed;
  background: var(--paper-soft) !important;
  color: var(--ink-4) !important;
  border-color: var(--rule) !important;
}

.card-hint {
  font-family: var(--font-body);
  font-size: var(--fs-micro);
  color: var(--ink-4);
  font-style: italic;
  margin-top: auto;
  padding-top: var(--sp-2);
}

@media (max-width: 1024px) {
  .section-body {
    padding-left: 0;
  }
  .export-grid {
    grid-template-columns: 1fr;
  }
}
</style>
