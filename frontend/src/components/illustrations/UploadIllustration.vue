<!--
  UploadIllustration.vue
  用于 SampleTest 的上传区域。
  主题：脑部 MRI 扫描 + 上传箭头，体现 Lite-Mamba 的医学影像场景。
  风格：editorial medical illustration，深墨绿主色，淡琥珀色焦点。
-->
<template>
  <svg
    class="upload-illustration"
    :width="size"
    :height="size"
    viewBox="0 0 240 180"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    role="img"
    aria-label="上传 MRI 影像"
  >
    <!-- 渐变定义 -->
    <defs>
      <linearGradient id="brainGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.85" />
        <stop offset="100%" stop-color="var(--accent-deep, #0c5e57)" stop-opacity="0.95" />
      </linearGradient>
      <linearGradient id="mriGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.18" />
        <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.04" />
      </linearGradient>
      <radialGradient id="tumorGrad" cx="0.5" cy="0.5" r="0.5">
        <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.6" />
        <stop offset="100%" stop-color="#f59e0b" stop-opacity="0" />
      </radialGradient>
    </defs>

    <!-- 三视图缩略（冠状/矢状/水平面）作为底纹 -->
    <g class="frames" opacity="0.5">
      <rect x="20" y="30" width="56" height="56" rx="2" fill="url(#mriGrad)" stroke="var(--rule-strong)" stroke-width="0.8" />
      <rect x="84" y="30" width="56" height="56" rx="2" fill="url(#mriGrad)" stroke="var(--rule-strong)" stroke-width="0.8" />
      <rect x="52" y="94" width="56" height="56" rx="2" fill="url(#mriGrad)" stroke="var(--rule-strong)" stroke-width="0.8" />
      <!-- 十字定位线 -->
      <line x1="48" y1="58" x2="48" y2="58" stroke="var(--rule)" stroke-width="0.6" />
    </g>

    <!-- 脑部主视图（冠状面） -->
    <g class="brain" transform="translate(140, 90)">
      <!-- 脑部轮廓 -->
      <path
        d="M 0 -42
           C -22 -42, -34 -28, -34 -10
           C -38 -2, -38 8, -32 14
           C -32 24, -24 32, -14 34
           C -10 38, -4 40, 0 40
           C 4 40, 10 38, 14 34
           C 24 32, 32 24, 32 14
           C 38 8, 38 -2, 34 -10
           C 34 -28, 22 -42, 0 -42 Z"
        fill="url(#brainGrad)"
        opacity="0.92"
      />
      <!-- 大脑沟回（简化的脑回曲线） -->
      <g stroke="var(--paper)" stroke-width="0.8" fill="none" opacity="0.55">
        <path d="M -18 -28 C -14 -22, -10 -18, -16 -10" />
        <path d="M -20 -8 C -12 -4, -8 4, -16 14" />
        <path d="M 16 -28 C 12 -22, 8 -18, 14 -10" />
        <path d="M 18 -8 C 10 -4, 6 4, 14 14" />
        <path d="M -8 -30 C -4 -20, -4 -10, -8 0" />
        <path d="M 8 -30 C 4 -20, 4 -10, 8 0" />
        <path d="M -4 0 C 0 8, 0 16, -4 24" />
        <path d="M 4 0 C 0 8, 0 16, 4 24" />
      </g>
      <!-- 中线 -->
      <line x1="0" y1="-40" x2="0" y2="40" stroke="var(--paper)" stroke-width="0.6" stroke-dasharray="2 2" opacity="0.5" />
      <!-- 肿瘤区域（琥珀色高亮）-->
      <ellipse cx="-10" cy="8" rx="14" ry="11" fill="url(#tumorGrad)" />
      <ellipse cx="-10" cy="8" rx="8" ry="6" fill="#f59e0b" opacity="0.45" />
      <ellipse cx="-10" cy="8" rx="4" ry="3" fill="#f59e0b" opacity="0.7" />
      <!-- 肿瘤轮廓标注线 -->
      <circle cx="-10" cy="8" r="14" fill="none" stroke="#f59e0b" stroke-width="0.6" stroke-dasharray="1.5 1.5" opacity="0.6" />
    </g>

    <!-- 上传箭头（从下方指向脑部）-->
    <g class="upload-arrow" transform="translate(140, 142)">
      <!-- 路径 -->
      <path
        d="M 0 12 L 0 -12 M -8 -4 L 0 -12 L 8 -4"
        stroke="var(--accent)"
        stroke-width="2"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <!-- 底部横线 -->
      <line x1="-12" y1="14" x2="12" y2="14" stroke="var(--accent)" stroke-width="2" stroke-linecap="round" opacity="0.4" />
    </g>

    <!-- 装饰小点（模拟扫描层）-->
    <g class="dots" fill="var(--accent)" opacity="0.35">
      <circle cx="48" cy="58" r="0.8" />
      <circle cx="112" cy="58" r="0.8" />
      <circle cx="80" cy="122" r="0.8" />
      <circle cx="180" cy="60" r="0.8" />
      <circle cx="200" cy="120" r="0.8" />
    </g>
  </svg>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: number | string
  }>(),
  { size: 200 }
)
</script>

<style scoped>
.upload-illustration {
  display: block;
  margin: 0 auto;
  user-select: none;
  pointer-events: none;
}

.frames,
.brain,
.upload-arrow,
.dots {
  transition: transform 400ms cubic-bezier(0.16, 1, 0.3, 1);
  transform-box: fill-box;
  transform-origin: center;
}

.upload-illustration:hover .brain {
  transform: translate(140px, 88px) scale(1.04);
}

.upload-illustration:hover .upload-arrow {
  transform: translate(140px, 138px);
}

@media (prefers-reduced-motion: reduce) {
  .upload-illustration :is(.frames, .brain, .upload-arrow, .dots) {
    transition: none;
  }
}
</style>
