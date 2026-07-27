"""npy 标签图读取工具"""

from pathlib import Path

import numpy as np


def load_labelmap(path: str | Path) -> np.ndarray:
    """加载 .npy 格式的 3D 标签图

    自动处理常见维度情况：
        - 3D (D, H, W)：直接返回
        - 4D (C, D, H, W) / (D, H, W, C)：移除大小为 1 的通道维
        - 4D one-hot (D, H, K, W) / (D, H, W, K)：按 argmax 还原为类别索引
        - 5D：先 squeeze 所有大小为 1 的维度，再按上述规则处理

    Args:
        path: npy 文件路径

    Returns:
        np.ndarray: shape [D, H, W], dtype int32, 值 0-3

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件格式不正确
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"标签图文件不存在: {path}")

    data = np.load(str(path))

    # 第一步：移除所有大小为 1 的维度（如 channel=1、batch=1）
    data = np.squeeze(data)

    # 第二步：如果仍为 4D，尝试按 one-hot 还原
    if data.ndim == 4:
        # 找到大小为类别数（2/3/4）的维度作为 one-hot 类别维
        class_axis = None
        for axis_idx, dim_size in enumerate(data.shape):
            if dim_size in (2, 3, 4):
                class_axis = axis_idx
                break

        if class_axis is not None and np.all((data == 0) | (data == 1)):
            # one-hot 编码：argmax 返回 0..K-1
            argmax = np.argmax(data, axis=class_axis)
            # 该位置所有类都为 0 → 背景；否则类别索引 = argmax + 1
            # （BraTS 中类别 1/2/3 对应 one-hot 的 3 维）
            has_class = data.sum(axis=class_axis) > 0
            num_classes = data.shape[class_axis]
            offset = 1 if num_classes == 3 else 0
            data = np.where(has_class, argmax + offset, 0)
        else:
            # 非 one-hot：尝试再移除一个大小为 1 的维度，或取第一通道
            if 1 in data.shape:
                data = np.squeeze(data, axis=data.shape.index(1))
            else:
                # 取第 0 维作为通道，丢弃
                data = data[0]

    if data.ndim != 3:
        raise ValueError(
            f"无法识别的标签图形状: {data.shape}，期望 3D (D, H, W)"
        )

    return data.astype(np.int32)


def extract_slice(
    volume: np.ndarray,
    plane: str = "axial",
    index: int | None = None,
) -> np.ndarray:
    """从 3D 体积中提取单个 2D 切片

    Args:
        volume: 3D numpy array [D, H, W]
        plane: 'axial'(D), 'sagittal'(W), 'coronal'(H)
        index: 切片索引，None 则返回中间层；超出范围时自动回退到中间层

    Returns:
        2D numpy array
    """
    # 先确定该平面的总切片数与轴向
    if plane == "axial":
        max_idx = volume.shape[0]
    elif plane == "sagittal":
        max_idx = volume.shape[2]
    elif plane == "coronal":
        max_idx = volume.shape[1]
    else:
        raise ValueError(f"不支持的平面: {plane}")

    # 默认 / 越界 → 中间切片，避免 IndexError 与空气层纯白
    if index is None or index < 0 or index >= max_idx:
        index = max_idx // 2

    if plane == "axial":
        return volume[index, :, :]
    elif plane == "sagittal":
        return volume[:, :, index]
    elif plane == "coronal":
        return volume[:, index, :]


def label_to_color(label_map: np.ndarray) -> np.ndarray:
    """将标签图转换为 RGB 颜色图

    颜色映射:
        0 (Background):    [255, 255, 255] 白色
        1 (NCR/NET):       [231, 76, 60]   红色 (TC)
        2 (Edema):         [46, 204, 113]  绿色 (WT)
        3 (Enhancing Tumor): [52, 152, 219] 蓝色 (ET)

    Args:
        label_map: 2D 标签图

    Returns:
        RGB 颜色图 [H, W, 3]
    """
    color_map = {
        0: [255, 255, 255],  # 白色 - 背景
        1: [231, 76, 60],    # 红色 - NCR/NET (TC的一部分)
        2: [46, 204, 113],   # 绿色 - Edema (WT的一部分)
        3: [52, 152, 219],   # 蓝色 - ET
    }

    h, w = label_map.shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)

    for label, color in color_map.items():
        mask = label_map == label
        rgb[mask] = color

    return rgb
