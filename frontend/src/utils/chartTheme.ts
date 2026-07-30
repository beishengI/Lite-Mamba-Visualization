/**
 * ECharts 共享主题与色板
 *
 * 设计令牌（tokens.css）中的 CSS 变量无法直接传给 ECharts（canvas 渲染），
 * 这里以字面值同步一份，所有图表组件统一从此导入，避免色值散落。
 * 修改 tokens.css 中相关颜色时，记得同步本文件。
 */

// ===== 设计令牌字面值（与 tokens.css 保持同步） =====
export const TOKENS = {
  // 文字色阶
  ink1: '#1A1A1A', // 主标题
  ink2: '#2E2E2E', // 正文
  ink3: '#555555', // 次要文字
  ink4: '#7A7A7A', // 辅助文字
  ink5: '#A8A39A', // 占位

  // 强调色
  accent: '#00857A',
  accentSoft: '#E6F2F0',

  // 信号色
  signalPos: '#2F7A3E',
  signalNeg: '#B0341E',
  signalWarn: '#B8860B',
  signalInfo: '#2856A0',

  // 肿瘤区域色
  regionNcr: '#B0341E', // NCR/NET
  regionEdema: '#2F7A3E', // Edema
  regionEt: '#2856A0', // ET

  // 表面
  surface: '#FFFFFF',
  surfaceSunk: '#F5F2EC',
  paper: '#FAF8F4',
  paperSoft: '#F3F0E9',

  // 发丝
  rule: '#E8E4DC',
  ruleStrong: '#D4CFC4',
} as const

// ===== 肿瘤区域色映射（替代旧 #E74C3C/#2ECC71/#3498DB 三原色） =====
export const REGION_COLORS: Record<string, string> = {
  TC: TOKENS.regionNcr,
  WT: TOKENS.regionEdema,
  ET: TOKENS.regionEt,
}

// ===== 实验分组色板（低饱和、与编辑式美学一致） =====
export const GROUP_COLORS: Record<string, string> = {
  baseline: TOKENS.ink4,        // 基线：中灰
  width: TOKENS.signalInfo,     // 宽度消融：深蓝
  ablation: TOKENS.signalWarn,  // 模块消融：琥珀
  comparison: TOKENS.ink3,      // SOTA对比：浓灰
  final: TOKENS.accent,         // 最终模型：强调绿
}

// ===== 多系列扩展色板（雷达图等需多色场景） =====
export const SERIES_PALETTE: string[] = [
  TOKENS.accent,        // 0 强调
  TOKENS.signalInfo,    // 1 深蓝
  TOKENS.signalWarn,    // 2 琥珀
  TOKENS.signalPos,     // 3 深绿
  TOKENS.signalNeg,     // 4 砖红
  TOKENS.ink3,          // 5 浓灰
  TOKENS.ink4,          // 6 中灰
  '#6B5B95',            // 7 紫灰（低饱和）
  '#88A09E',            // 8 青灰
  '#B5651D',            // 9 棕褐
  '#5C8AC0',            // 10 中蓝
  '#9C6B98',            // 11 暗紫
]

// ===== 统一 axis 样式 =====
export function makeAxisStyle() {
  return {
    axisLine: { lineStyle: { color: TOKENS.ruleStrong } },
    axisTick: { lineStyle: { color: TOKENS.ruleStrong } },
    axisLabel: {
      color: TOKENS.ink3,
      fontFamily: 'IBM Plex Sans, PingFang SC, sans-serif',
      fontSize: 11,
    },
    splitLine: { lineStyle: { color: TOKENS.rule, type: 'dashed' as const } },
  }
}

// ===== 统一 tooltip 样式 =====
export function makeTooltipStyle() {
  return {
    backgroundColor: 'rgba(26, 26, 26, 0.92)',
    borderColor: 'transparent',
    borderRadius: 4,
    padding: [8, 12],
    textStyle: {
      color: '#FFFFFF',
      fontFamily: 'IBM Plex Sans, PingFang SC, sans-serif',
      fontSize: 12,
    },
    axisPointer: {
      type: 'shadow' as const,
      shadowStyle: { color: 'rgba(0, 133, 122, 0.06)' },
    },
  }
}

// ===== 统一 legend 样式 =====
export function makeLegendStyle() {
  return {
    top: 4,
    left: 'center',
    textStyle: {
      color: TOKENS.ink3,
      fontFamily: 'IBM Plex Sans, PingFang SC, sans-serif',
      fontSize: 12,
    },
    itemWidth: 12,
    itemHeight: 8,
    itemGap: 16,
  }
}

/**
 * 统一动画配置：让所有柱状图/折线图"优雅地长大"。
 * - 入场 800ms cubic-out：自然减速
 * - 更新 400ms cubic-in-out：切换数据时平滑
 * - 整体抬升感：n 列错峰 30ms
 */
export function makeAnimationStyle() {
  return {
    animation: true,
    animationDuration: 800,
    animationEasing: 'cubicOut' as const,
    animationDelay: (idx: number) => idx * 30,
    animationDurationUpdate: 400,
    animationEasingUpdate: 'cubicInOut' as const,
    // hover 强调：聚焦当前系列，其他半透明
    animationThreshold: 8000,
  }
}

/** 柱状图标准 series 配置：增长动画 + hover 聚焦 */
export function makeBarSeriesEmphasis(barWidth = 10) {
  return {
    barWidth,
    emphasis: {
      focus: 'series' as const,
      itemStyle: { shadowBlur: 12, shadowColor: 'rgba(0, 133, 122, 0.18)' },
    },
  }
}

// ===== 工具函数：按分组获取颜色 =====
export function getGroupColor(group: string): string {
  return GROUP_COLORS[group] ?? TOKENS.ink4
}

// ===== 工具函数：按索引获取系列色 =====
export function getSeriesColor(index: number): string {
  return SERIES_PALETTE[index % SERIES_PALETTE.length]
}
