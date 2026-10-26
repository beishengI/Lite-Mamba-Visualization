"""标签体 → 3D 表面网格构建工具（marching cubes）

坐标约定（与 npy_reader.extract_slice 严格一致）：
    体数据 shape = [D, H, W]，axial 沿 axis0、coronal 沿 axis1、sagittal 沿 axis2。
    世界坐标 world = (W 索引, H 索引, D 索引) × spacing，三个裁剪平面法向分别为 +X/-X(sagittal)、
    +Y/-Y(coronal)、+Z/-Z(axial)，保证与三视图滑块语义一一对应。

区域语义沿用 label_processor：WT={1,2,3}，TC={1,3}，ET={3}。
"""

import numpy as np
from scipy import ndimage

# 区域定义：key 用于前后端协议，name 展示用，color 为前端默认材质色。
# brain/mri 为 MRI 强度派生的脑组织外壳（非标签派生），label=0 仅为占位。
# skull 为可选颅骨质感外壳（视觉增强，非解剖）；skull 不参与标签分割。
REGIONS: list[dict] = [
    {"key": "wt", "label": 1, "name": "Whole Tumor", "color": "#7BB662"},
    {"key": "tc", "label": 2, "name": "Tumor Core", "color": "#B0341E"},
    {"key": "et", "label": 3, "name": "Enhancing Tumor", "color": "#2856A0"},
    {"key": "brain", "label": 0, "name": "脑组织", "color": "#C9BFB2"},
    {"key": "skull", "label": 0, "name": "颅骨外壳", "color": "#E8E2D6"},
]


def ensure_label_volume(raw: np.ndarray) -> np.ndarray:
    """把任意维度的标签数组归一化为 int32 3D，语义与 npy_reader.load_labelmap 一致

    空间轴序保持输入原样（由调用方负责对齐 [D,H,W]），仅折叠通道维。
    兼容多通道分割输出的两类格式：
      1. 嵌套二值区域图（训练管线 5D 输出，如 [240,155,3,1,240]）：三通道互有
         重叠且满足 ET⊆TC⊆WT（BraTS 区域定义），按体素量升序即 [ET, TC, WT]，
         用集合差重建 label：3=ET、1=NCR=TC\\ET、2=ED=WT\\TC。
      2. 真 one-hot（通道互斥）：按 argmax 还原类别。
      其余：丢弃首个非空间通道。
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
        # 通道间存在重叠（同一体素多于一个通道为 1）→ 嵌套区域图而非 one-hot。
        # argmax 只会命中最前通道，会把 ET 静默吞进 TC，必须用集合差还原。
        if num_classes == 3 and bool((data.sum(axis=class_axis) > 1).any()):
            channels = np.moveaxis(data, class_axis, -1)
            et, tc, wt = sorted(
                (channels[..., i] for i in range(3)),
                key=lambda mask: int(mask.sum()),
            )
            label = np.zeros(channels.shape[:-1], dtype=np.int32)
            label[(wt > 0) & (tc == 0)] = 2  # ED = WT \ TC
            label[tc > 0] = 1                 # NCR = TC \ ET（ET 体素稍后覆盖为 3）
            label[et > 0] = 3                 # ET
            return label

        has_class = data.sum(axis=class_axis) > 0
        argmax = np.argmax(data, axis=class_axis)
        offset = 1 if num_classes == 3 else 0
        return np.where(has_class, argmax + offset, 0).astype(np.int32)

    # 非空间通道兜底：与 load_labelmap 相同的"取第 0 维"策略逐级折叠
    while data.ndim > 3:
        data = np.take(data, 0, axis=0)
    return data.astype(np.int32)


def _keep_significant_components(mask: np.ndarray, min_ratio: float = 0.01) -> np.ndarray:
    """仅保留 ≥ 最大连通域体积 min_ratio 的子区域，过滤噪声碎片。

    与"只保留最大连通域"相比，可同时保住多灶病灶、降采样后断裂的脑块，
    避免网格出现"病灶/脑结构不完整"；min_ratio=0.01 足以滤除孤立噪点。
    """
    cc_labels, n_cc = ndimage.label(mask)
    if n_cc <= 1:
        return mask
    sizes = np.bincount(cc_labels.ravel())
    sizes[0] = 0
    keep = sizes >= max(1, int(sizes.max() * min_ratio))
    keep[0] = False
    return keep[cc_labels]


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

    # 仅保留 ≥ 最大块 1% 的连通域，避免降采样引入的噪点碎片，
    # 同时保住多灶病灶/断裂病灶，防止肿瘤网格"不完整"
    mask = _keep_significant_components(mask)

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


def _convex_fill_upsample(mask: np.ndarray, inner_ds: int = 2) -> np.ndarray:
    """对脑掩码做凸包填充，把颅顶/颅底薄壳补成闭合实心椭球。

    t1c（去骨）颅顶脑实质是薄而弯的片层，marching_cubes 只提取出开顶的"碗"，
    视觉上颅顶缺失。凸包将整个掩码包裹成凸实心体，闭合颅顶并保留对位。

    全分辨率 convex_hull_image 在 240³ 上过慢，故先降采样求凸包再上采样，
    inner_ds 控制降采样倍率（越小越精确但越慢）。
    """
    from skimage import morphology

    if mask.ndim != 3:
        return mask
    ds = max(1, int(inner_ds))
    if ds == 1:
        return morphology.convex_hull_image(mask)
    hull_ds = morphology.convex_hull_image(mask[::ds, ::ds, ::ds])
    # 上采样回原分辨率（repeat 后裁剪到与 mask 一致）
    hull = np.repeat(np.repeat(np.repeat(hull_ds.astype(bool), ds, axis=0), ds, axis=1), ds, axis=2)
    return hull[: mask.shape[0], : mask.shape[1], : mask.shape[2]]


def build_brain_mesh(
    mri: np.ndarray,
    downsample: int = 2,
    sigma: float = 0.7,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """从 MRI 强度体提取脑组织外壳表面网格（用于 3D 立体模型的实体外壳）

    Args:
        mri: float/任意数值 3D [D, H, W]，原始强度（未归一化亦可）
        downsample: 步长降采样倍数（1=全分辨率）
        sigma: marching cubes 前的高斯平滑强度（比肿瘤网格更强，追求光滑颅形）

    Returns:
        (verts, normals, faces)，坐标为降采样后的体素索引空间；失败返回 None。
        所有异常静默降级：无 MRI 或提取失败时前端只展示肿瘤网格。
    """
    from skimage import measure

    try:
        data = np.asarray(mri, dtype=np.float32)
        if data.ndim != 3 or not np.isfinite(data).any():
            return None

        ds = max(1, int(downsample))
        if ds > 1:
            data = data[::ds, ::ds, ::ds]

        # 百分位阈值：以体强度中位数为锚，取低比例分离组织与背景空气。
        # 注意不能用过高比例（如 0.35）：t1c 颅顶/皮质强度偏低，会把它们滤成空气，
        # 导致脑壳只剩中部横切薄壳（"碗"）。降至 0.12 才覆盖完整脑实质。
        p50 = float(np.percentile(data[data > 0], 50)) if (data > 0).any() else 0.0
        if p50 <= 0:
            return None
        mask = data > p50 * 0.12
        if not mask.any():
            return None

        # 闭运算填补脑表面小孔洞，再填充内部空腔（脑室等保留填充，外壳求整体）
        struct = ndimage.generate_binary_structure(3, 1)
        mask = ndimage.binary_closing(mask, structure=struct, iterations=2)
        mask = ndimage.binary_fill_holes(mask)

        # 不做连通域过滤、不做凸包：前者会把颅顶薄层当次级连通域丢弃（顶部缺块），
        # 后者会把脑壳填成光滑实心蛋、抹平沟回细节（精度下降）。保留原始脑形态。

        smoothed = ndimage.gaussian_filter(mask.astype(np.float32), sigma=sigma)
        verts, faces, normals, _ = measure.marching_cubes(
            smoothed, level=0.5, gradient_direction="ascent"
        )
        if len(verts) == 0 or len(faces) == 0:
            return None

        return (
            verts.astype(np.float32),
            normals.astype(np.float32),
            faces.astype(np.uint32),
        )
    except Exception:  # noqa: BLE001 - 外壳为增强项，失败不应阻塞肿瘤网格展示
        return None


def _loft_close(shell: np.ndarray, pad: int = 3) -> np.ndarray:
    """纵向放样闭合颅顶/颅底（保留横截面轮廓，不使用整体凸包）。

    对每个 (H, W) 列，若该列存在脑组织，则把它沿 D 轴(上下)的非零区间
    向两端各外扩 `pad` 层并填满，使颅顶/颅底成为平滑穹隆而非薄片或开口；
    横截面内的额/颞/枕轮廓保持不变。

    Args:
        shell: bool [D, H, W]，已闭合的加厚脑掩码
        pad: 上下端各外扩的体素数（≈颅骨厚度，构穹隆）
    """
    D, H, W = shell.shape
    if not shell.any():
        return shell
    out = shell.copy()
    col_has = shell.any(axis=0)  # [H, W]
    d_idx = np.arange(D).reshape(D, 1, 1)
    max_d = np.where(shell, d_idx, -1).max(axis=0)  # 每列 D 轴最大非零索引
    min_d = np.where(shell, d_idx, D).min(axis=0)   # 每列 D 轴最小非零索引
    pad_idx = np.arange(D).reshape(D, 1, 1)
    fill = (pad_idx >= (min_d - pad)[None]) & (pad_idx <= (max_d + pad)[None]) & col_has[None]
    return out | fill


def build_skull_mesh(
    mri: np.ndarray,
    downsample: int = 2,
    sigma: float = 1.2,
    skull_thickness: int = 10,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """从 MRI 强度体构造"颅骨质感外壳"表面网格（视觉增强，非真实解剖）

    数据为已去骨 t1c（无颅骨信号），只能基于脑组织轮廓近似构造：
    脑掩码整脑 → 膨胀出颅骨厚度（保留额/颞/枕/颅顶的横截面轮廓）→
    纵向放样闭合颅顶/颅底（替代整体凸包避免磨平细节）→ 闭运算+填洞 → 平滑提取表面。
    返回完整闭合、贴近真实头骨轮廓的外壳；任何失败返回 None（由上层走椭球兜底）。

    Args:
        mri: float 3D [D, H, W]，原始强度
        downsample: 步长降采样倍数（1=全分辨率）
        sigma: marching cubes 前高斯平滑强度（追求光滑颅形）
        skull_thickness: 颅骨厚度的原始体素数（外扩量，构穹隆与闭合）
    """
    from skimage import measure

    try:
        data = np.asarray(mri, dtype=np.float32)
        if data.ndim != 3 or not np.isfinite(data).any():
            return None

        ds = max(1, int(downsample))
        if ds > 1:
            data = data[::ds, ::ds, ::ds]

        p50 = float(np.percentile(data[data > 0], 50)) if (data > 0).any() else 0.0
        if p50 <= 0:
            return None
        mask = data > p50 * 0.12
        if not mask.any():
            return None
        struct = ndimage.generate_binary_structure(3, 1)
        mask = ndimage.binary_closing(mask, structure=struct, iterations=2)
        mask = ndimage.binary_fill_holes(mask)

        # 膨胀出颅骨厚度（保留脑的横截面轮廓）
        thickness = max(1, int(round(skull_thickness / ds)))
        expanded = ndimage.binary_dilation(mask, structure=struct, iterations=thickness)
        shell = ndimage.binary_fill_holes(expanded)
        # 纵向放样闭合颅顶/颅底，形成完整穹隆（不去整体凸包，保细节）
        shell = _loft_close(shell, pad=thickness)
        shell = ndimage.binary_closing(shell, structure=struct, iterations=1)
        shell = ndimage.binary_fill_holes(shell)

        smoothed = ndimage.gaussian_filter(shell.astype(np.float32), sigma=sigma)
        verts, faces, normals, _ = measure.marching_cubes(
            smoothed, level=0.5, gradient_direction="ascent"
        )
        if len(verts) == 0 or len(faces) == 0:
            return None

        return (
            verts.astype(np.float32),
            normals.astype(np.float32),
            faces.astype(np.uint32),
        )
    except Exception:  # noqa: BLE001 - 外壳为增强项，失败由上层走椭球兜底
        return None


def skull_from_bbox(
    volume: np.ndarray,
    downsample: int = 2,
    sigma: float = 1.2,
    skull_thickness: int = 10,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """基于标签体包围盒构造闭合三轴椭球颅骨（兜底，无 MRI 或脑掩码异常时使用）

    用于：MRI 轴对齐失败 / 上传预测无 MRI 时，仍能给出完整闭合的颅骨外壳。

    Args:
        volume: 标签体 3D 数组 [D, H, W]（可任意形状，内部会归一化+降采样）
        downsample: 步长降采样倍数（1=全分辨率）
        sigma: marching cubes 前高斯平滑强度
        skull_thickness: 颅骨厚度的原始体素数（外扩量）
    """
    from skimage import measure

    try:
        vol = ensure_label_volume(np.asarray(volume))
        ds = max(1, int(downsample))
        if ds > 1:
            vol = vol[::ds, ::ds, ::ds]
        idx = np.where(vol > 0)
        if idx[0].size == 0:
            return None

        ext = max(1, int(round(skull_thickness / ds)))
        centers = [
            (float(idx[a].min()) + float(idx[a].max())) / 2
            for a in range(3)
        ]
        radii = [
            max(4.0, (float(idx[a].max()) - float(idx[a].min())) / 2 + ext)
            for a in range(3)
        ]

        d0, h0, w0 = [float(x) for x in vol.shape]
        zz, yy, xx = np.ogrid[: int(d0), : int(h0), : int(w0)]
        ell = (
            ((xx - centers[2]) / radii[2]) ** 2
            + ((yy - centers[1]) / radii[1]) ** 2
            + ((zz - centers[0]) / radii[0]) ** 2
        ) <= 1.0

        smoothed = ndimage.gaussian_filter(ell.astype(np.float32), sigma=sigma)
        verts, faces, normals, _ = measure.marching_cubes(
            smoothed, level=0.5, gradient_direction="ascent"
        )
        if len(verts) == 0 or len(faces) == 0:
            return None

        return (
            verts.astype(np.float32),
            normals.astype(np.float32),
            faces.astype(np.uint32),
        )
    except Exception:  # noqa: BLE001 - 兜底失败不阻塞链路
        return None
