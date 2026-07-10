"""npy 标签图读取工具"""

from pathlib import Path

import numpy as np


def load_labelmap(path: str | Path) -> np.ndarray:
    """加载 .npy 格式的 3D 标签图

    Args:
        path: npy 文件路径

    Returns:
        np.ndarray: shape [D, H, W], dtype int, 值 0-3

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件格式不正确
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"标签图文件不存在: {path}")

    data = np.load(str(path))

    if data.ndim == 4:
        # 如果有通道维度，取第一个通道
        data = np.squeeze(data, axis=0)
    if data.ndim == 5:
        data = np.squeeze(data, axis=(0, -1))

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
        index: 切片索引，None 则返回中间层

    Returns:
        2D numpy array
    """
    if index is None:
        index = volume.shape[0] // 2 if plane == "axial" else volume.shape[1] // 2

    if plane == "axial":
        return volume[index, :, :]
    elif plane == "sagittal":
        return volume[:, :, index]
    elif plane == "coronal":
        return volume[:, index, :]
    else:
        raise ValueError(f"不支持的平面: {plane}")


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
