"""标签处理工具（BraTS 标签映射）"""

import numpy as np


def compute_region_map(label_map: np.ndarray) -> dict[str, np.ndarray]:
    """将 BraTS 4类标签转换为 3个肿瘤区域的二值掩码

    Args:
        label_map: 3D 标签图, 值 0(背景) / 1(NCR/NET) / 2(Edema) / 3(ET)

    Returns:
        dict with keys 'TC', 'WT', 'ET', each is a bool mask
    """
    # TC = Label 1 + Label 3
    tc = (label_map == 1) | (label_map == 3)
    # WT = Label 1 + Label 2 + Label 3
    wt = (label_map == 1) | (label_map == 2) | (label_map == 3)
    # ET = Label 3
    et = label_map == 3

    return {"TC": tc, "WT": wt, "ET": et}


def encode_regions_for_overlay(
    prediction: np.ndarray,
    ground_truth: np.ndarray | None = None,
) -> np.ndarray:
    """将预测和真实标签编码为叠加显示的 RGB 图像

    Args:
        prediction: 预测标签 2D slice
        ground_truth: 真实标签 2D slice (可选)

    Returns:
        RGB 图像 [H, W, 3]
    """
    # 预测标签颜色（半透明度由overlay_control处理）
    pred_color = {
        0: [255, 255, 255],  # 背景 - 白色
        1: [255, 100, 100],  # NCR/NET - 浅红
        2: [100, 255, 100],  # Edema - 浅绿
        3: [100, 100, 255],  # ET - 浅蓝
    }

    gt_color = {
        0: [255, 255, 255],
        1: [200, 50, 50],   # NCR/NET - 深红
        2: [50, 200, 50],   # Edema - 深绿
        3: [50, 50, 200],   # ET - 深蓝
    }

    h, w = prediction.shape
    rgb = np.ones((h, w, 3), dtype=np.uint8) * 255

    for label, color in pred_color.items():
        mask = prediction == label
        rgb[mask] = color

    return rgb
