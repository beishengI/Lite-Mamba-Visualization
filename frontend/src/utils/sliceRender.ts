// 切片合成渲染工具：将后端返回的 MRI 灰度 + GT/预测标签合成为 PNG data URL
// 颜色映射与叠加规则保持与 SliceViewer 一致（供 AI 解读弹窗内切换切片截图等场景）
import type { SliceData } from "../types";

export interface SliceRenderOptions {
  /** 叠加透明度（默认 0.5，与查看器默认值一致） */
  opacity?: number;
  /** 是否叠加预测结果（默认 true） */
  showPrediction?: boolean;
}

// 与 SliceViewer labelColors 保持一致（设计令牌中的肿瘤区域色）
const LABEL_COLORS: Record<number, [number, number, number]> = {
  0: [255, 255, 255], // 背景 白色
  1: [176, 52, 30], // NCR/NET var(--region-ncr)
  2: [47, 122, 62], // Edema var(--region-edema)
  3: [40, 86, 160], // ET var(--region-et)
};

/** 将切片数据渲染为叠加合成图（离屏 canvas），失败返回 null */
export function renderSliceToDataUrl(
  data: SliceData,
  opts: SliceRenderOptions = {}
): string | null {
  const { opacity = 0.5, showPrediction = true } = opts;
  const { prediction, ground_truth, mri } = data;

  const hasGT = ground_truth.length > 0 && ground_truth[0]?.length > 0;
  const hasMRI = !!(mri && mri.length > 0 && mri[0]?.length > 0);
  const height = hasMRI
    ? mri!.length
    : hasGT
      ? ground_truth.length
      : prediction.length;
  const width = hasMRI
    ? (mri![0]?.length ?? 0)
    : hasGT
      ? (ground_truth[0]?.length ?? 0)
      : (prediction[0]?.length ?? 0);
  if (width === 0 || height === 0) return null;

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const imageData = ctx.createImageData(width, height);
  const pixels = imageData.data;

  for (let y = 0; y < height; y++) {
    const rowOffset = y * width * 4;
    for (let x = 0; x < width; x++) {
      const idx = rowOffset + x * 4;
      if (hasMRI) {
        // MRI 灰度背景
        const mriValue = mri![y][x] ?? 0;
        pixels[idx] = mriValue;
        pixels[idx + 1] = mriValue;
        pixels[idx + 2] = mriValue;
        pixels[idx + 3] = 255;

        // 半透明叠加 ground_truth（label 1-3）
        if (hasGT) {
          const gt = ground_truth[y][x] ?? 0;
          if (gt !== 0) {
            const gtColor = LABEL_COLORS[gt] || LABEL_COLORS[0];
            pixels[idx] = (pixels[idx] * (1 - opacity) + gtColor[0] * opacity) | 0;
            pixels[idx + 1] = (pixels[idx + 1] * (1 - opacity) + gtColor[1] * opacity) | 0;
            pixels[idx + 2] = (pixels[idx + 2] * (1 - opacity) + gtColor[2] * opacity) | 0;
          }
        }

        // 半透明叠加 prediction（label 1-3）
        if (showPrediction) {
          const pred = prediction[y]?.[x] ?? 0;
          if (pred !== 0) {
            const predColor = LABEL_COLORS[pred] || LABEL_COLORS[0];
            pixels[idx] = (pixels[idx] * (1 - opacity) + predColor[0] * opacity) | 0;
            pixels[idx + 1] = (pixels[idx + 1] * (1 - opacity) + predColor[1] * opacity) | 0;
            pixels[idx + 2] = (pixels[idx + 2] * (1 - opacity) + predColor[2] * opacity) | 0;
          }
        }
      } else if (hasGT) {
        // 无 MRI：GT 为底，预测叠加其上
        const gt = ground_truth[y][x] ?? 0;
        const pred = prediction[y]?.[x] ?? 0;
        const gtColor = LABEL_COLORS[gt] || LABEL_COLORS[0];
        pixels[idx] = gtColor[0];
        pixels[idx + 1] = gtColor[1];
        pixels[idx + 2] = gtColor[2];
        pixels[idx + 3] = 255;
        if (showPrediction && pred !== 0) {
          const predColor = LABEL_COLORS[pred] || LABEL_COLORS[0];
          pixels[idx] = (pixels[idx] * (1 - opacity) + predColor[0] * opacity) | 0;
          pixels[idx + 1] = (pixels[idx + 1] * (1 - opacity) + predColor[1] * opacity) | 0;
          pixels[idx + 2] = (pixels[idx + 2] * (1 - opacity) + predColor[2] * opacity) | 0;
        }
      } else {
        // 仅预测
        const pred = prediction[y]?.[x] ?? 0;
        const predColor = LABEL_COLORS[pred] || LABEL_COLORS[0];
        pixels[idx] = predColor[0];
        pixels[idx + 1] = predColor[1];
        pixels[idx + 2] = predColor[2];
        pixels[idx + 3] = 255;
      }
    }
  }

  ctx.putImageData(imageData, 0, 0);
  return canvas.toDataURL("image/png");
}
