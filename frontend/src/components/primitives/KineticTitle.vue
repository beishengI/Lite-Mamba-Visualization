<!--
  KineticTitle.vue
  ────────────────────────────────────────────────────────────────
  字符级 kinetic typography — 标题逐字符浮现（伴随 blur 渐清 + 上移）

  灵感：Editorial 杂志的「封面翻开」式入场
  实现：纯 CSS 动画 + 每字符的内联 --char-delay

  用法：
    <KineticTitle text="在线推理" :char-stagger="40" :duration="500" />
    <KineticTitle text="BraTS" tag="h2" :start-delay="200" />
-->
<template>
  <component
    :is="tag"
    class="kinetic-title"
    :class="{ 'is-revealed': revealed }"
  >
    <span
      v-for="(item, i) in spans"
      :key="i"
      class="kt-char"
      :class="item.cls"
      :style="{
        '--kt-delay': `${startDelay + i * charStagger}ms`,
        '--kt-duration': `${duration}ms`,
      }"
      aria-hidden="true"
      >{{ item.ch }}</span
    >
    <span class="kt-sr">{{ text }}</span>
  </component>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

interface Props {
  /** 文本内容（支持换行符 \n → 强制 <br>） */
  text: string;
  /** 渲染标签，默认 span（避免 h1 嵌套 h1） */
  tag?: string;
  /** 字符间延迟（ms），默认 32 */
  charStagger?: number;
  /** 单字符动画时长（ms），默认 600 */
  duration?: number;
  /** 整体起始延迟（ms），默认 150 */
  startDelay?: number;
}

const props = withDefaults(defineProps<Props>(), {
  tag: "span",
  charStagger: 32,
  duration: 600,
  startDelay: 150,
});

const revealed = ref(false);
onMounted(() => {
  // 触发一次，CSS animation 自然播放
  revealed.value = true;
});

/** 把文本切成字符，并把 \n 标记为 'br' 类以便强制换行 */
const spans = computed(() => {
  const out: Array<{ ch: string; cls: string }> = [];
  for (const ch of props.text) {
    if (ch === "\n") {
      out.push({ ch: "", cls: "kt-line-break" });
    } else {
      out.push({ ch, cls: "" });
    }
  }
  return out;
});
</script>

<style scoped>
.kinetic-title {
  /* 保持原始排版（display、行高等由外部 class 决定） */
  margin: 0;
  /* inline-block 子元素不会破坏父级布局 */
}

.kt-char {
  display: inline-block;
  opacity: 0;
  transform: translateY(0.35em);
  filter: blur(4px);
  will-change: opacity, transform, filter;
  animation: kt-char-in var(--kt-duration, 600ms) var(--kt-delay, 0ms) both
    cubic-bezier(0.16, 1, 0.3, 1);
}

.kt-line-break {
  display: block;
  width: 100%;
  height: 0;
  /* 不可见占位元素 */
  pointer-events: none;
  animation: none !important;
  opacity: 0;
  transform: none;
  filter: none;
}

.kt-sr {
  /* 仅给屏幕阅读器读的纯文本 */
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@keyframes kt-char-in {
  0% {
    opacity: 0;
    transform: translateY(0.35em);
    filter: blur(4px);
  }
  60% {
    filter: blur(0.5px);
  }
  100% {
    opacity: 1;
    transform: translateY(0);
    filter: blur(0);
  }
}

@media (prefers-reduced-motion: reduce) {
  .kt-char {
    animation: none;
    opacity: 1;
    transform: none;
    filter: none;
  }
  .kt-sr {
    display: none;
  }
}
</style>
