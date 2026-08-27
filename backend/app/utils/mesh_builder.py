"""标签体 → 3D 表面网格构建工具（marching cubes）

坐标约定（与 npy_reader.extract_slice 严格一致）：
    体数据 shape = [D, H, W]，axial 沿 axis0、coronal 沿 axis1、sagittal 沿 axis2。
    世界坐标 world = (W 索引, H 索引, D 索引) × spacing，三个裁剪平面法向分别为 +X/-X(sagittal)、
    +Y/-Y(coronal)、+Z/-Z(axial)，保证与三视图滑块语义一一对应。

区域语义沿用 label_processor：WT={1,2,3}，TC={1,3}，ET={3}。
"""

import numpy as np
from scipy import ndimage

# 区域定义：key 用于前后端协议，name 展示用，color 为前端默认材质色
REGIONS: list[dict] = [
    {"key": "wt", "label": 1, "name": "Whole Tumor", "color": "#7BB662"},
    {"key": "tc", "label": 2, "name": "Tumor Core", "color": "#B0341E"},
    {"key": "et", "label": 3, "name": "Enhancing Tumor", "color": "#2856A0"},
]


def ensure_label_volume(raw: np.ndarray) -> np.ndarray:
    """把任意维度的标签数组归一化为 int32 3D [D, H, W]，语义与 npy_reader.load_labelmap 一致

    兼容 demo 扫描目录中的多通道分割输出，如 5D [240,155,3,1,240]：
    挤掉长度为 1 的维度后，若某轴尺寸为类别数(2/3/4)且取值均为 0/1，
    按 one-hot argmax 还原；否则丢弃首个非空间通道。
    """
    data = np.squeeze(np.asarray(raw))
    if data.ndim == 3:
        return data.astype(np.int32)

    class_axis = None
    for idx, size in enumerate(data.shape):
        if size in (2, 3, 4) and np.all((data == 0) | (data == 1)):
            class_axis = idx
            break

    if class_axis is not None:
        num_classes = data.shape[class_axis]
        has_class = data.sum(axis=class_axis) > 0
        argmax = np.argmax(data, axis=class_axis)
        offset = 1 if num_classes == 3 else 0
        return np.where(has_class, argmax + offset, 0).astype(np.int32)

    # 非空间通道兜底：与 load_labelmap 相同的"取第 0 维"策略逐级折叠
    while data.ndim > 3:
        data = np.take(data, 0, axis=0)
    return data.astype(np.int32)


def region_mask(volume: np.ndarray, region_label: int) -> np.ndarray:
    """按区域语义生成布尔掩码。region_label 即 REGIONS[].label"""
    if region_label == 1:   # WT：全部肿瘤标签
        return volume > 0
    if region_label == 2:   # TC：NCR + ET，不含水肿
        return (volume == 1) | (volume == 3)
    return volume == region_label


def build_region_mesh(
    mask: np.ndarray,
    downsample: int = 2,
    sigma: float = 0.7,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """从布尔掩码提取平滑表面网格

    Args:
        mask: bool [D, H, W]
        downsample: 步长降采样倍数（1=全分辨率），用于控制三角形数量
        sigma: marching cubes 前的高斯平滑强度（体素单位）

    Returns:
        (verts, normals, faces)：顶点/法线 float32 [N,3]、索引 uint32 [M,3]，
        坐标为降采样后的体素索引空间；空掩码返回 None
    """
    from skimage import measure

    if not mask.any():
        return None

    ds = max(1, int(downsample))
    if ds > 1:
        mask = mask[::ds, ::ds, ::ds]

    # 去除孤立小连通域，避免降采样引入的噪点碎片
    cc_labels, n_cc = ndimage.label(mask)
    if n_cc > 1:
        sizes = np.bincount(cc_labels.ravel())
        sizes[0] = 0
        mask = cc_labels == int(np.argmax(sizes))

    smoothed = ndimage.gaussian_filter(mask.astype(np.float32), sigma=sigma)

    try:
        verts, faces, normals, _ = measure.marching_cubes(
            smoothed, level=0.5, gradient_direction="ascent"
        )
    except (ValueError, RuntimeError):
        # 体素太少时 marching_cubes 可能无解
        return None

    if len(verts) == 0 or len(faces) == 0:
        return None

    return (
        verts.astype(np.float32),
        normals.astype(np.float32),
        faces.astype(np.uint32),
    )
