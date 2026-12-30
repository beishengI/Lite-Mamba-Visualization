import { defineStore } from "pinia";
import { ref, markRaw } from "vue";

/** 切片解读请求（由影像查看器 / 在线推理页发起，由全局悬浮助手承载会话） */
export interface SliceInterpretRequest {
  /** prediction：后端渲染快照（SampleTest 在线推理）；image：前端截图单图（Viewer3D 单实验）；compare：双模型对比图 */
  kind: "prediction" | "image" | "compare";
  predictionId?: string;
  plane?: string;
  modality?: string;
  index?: number;
  sliceTotal?: number;
  /** image 模式：当前切片合成图 dataURL */
  imageDataUrl?: string;
  /** 顶部说明文案 */
  contextLabel?: string;
  /** compare 模式：L/R 两张合成图与标签 */
  compareDataUrls?: { left: string; right: string };
  compareLabels?: { left: string; right: string };
  /** 翻页能力（由发起页面提供） */
  fetchSliceImage?: (index: number) => Promise<{ src: string; total: number }>;
  fetchCompareImage?: (index: number) => Promise<{
    left: string;
    right: string;
    total: number;
    labels?: { left: string; right: string };
  }>;
}

export const useAssistantStore = defineStore("assistant", () => {
  const open = ref(false);
  const sliceRequest = ref<SliceInterpretRequest | null>(null);
  /** 每次发起新的切片解读自增，驱动助手开启新会话（关闭后重开保留原会话） */
  const sessionSeq = ref(0);

  function startSliceInterpretation(req: SliceInterpretRequest) {
    sliceRequest.value = markRaw({ ...req });
    sessionSeq.value += 1;
    open.value = true;
  }

  function openGeneral() {
    open.value = true;
  }

  function clearSlice() {
    sliceRequest.value = null;
  }

  return { open, sliceRequest, sessionSeq, startSliceInterpretation, openGeneral, clearSlice };
});
