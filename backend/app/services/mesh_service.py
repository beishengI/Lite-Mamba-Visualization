"""3D 网格服务：标签体 → 表面网格二进制载荷（带磁盘缓存）

载荷格式（前端 src/api/mesh.ts 的 parseMeshPayload 对应解析）：
    b"LMESH" | uint32LE json_len | JSON 元数据 | 二进制段
    JSON 结构：{version, dims:[D,H,W], spacing:[sD,sH,sW], downsample,
               structures:[{key,name,color,vertex_count,index_count,
                            offsets:{positions,normals,indices},centroid,bbox}],
               hints:{axial,coronal,sagittal}}
    二进制段为各结构 positions(f32×3N)/normals(f32×3N)/indices(u32×3F) 的顺序拼接，
    offsets 为相对二进制段起始的字节偏移。

marching cubes 是 CPU 密集操作；端点以同步 def 声明走 FastAPI 线程池，
用全局锁串行化构建，避免并发请求重复计算同一网格。
"""

import hashlib
import itertools
import json
import logging
import os
import struct
import threading
import time
from pathlib import Path

import numpy as np
from scipy import ndimage

from app.core.config import settings
from app.services.nifti_service import _load_volume_cached
from app.utils.mesh_builder import REGIONS, build_brain_mesh, build_region_mesh, build_skull_mesh, ensure_label_volume, region_mask, skull_from_bbox
from app.utils.nifti_reader import load_nifti_mri

logger = logging.getLogger(__name__)

_MAGIC = b"LMESH"
# 线格式：8 字节魔数 | uint32LE JSON 实际长度 | JSON 补空格至 4 字节对齐 | 二进制段。
# 对齐保证前端可直接以 binary_start 为基址创建 Float32Array 视图（JS 要求字节偏移按元素对齐）。
_WIRE_MAGIC = b"LMESH\x00\x00\x00"
# v5：MRI 与标签体形状不一致时尝试轴置换对齐（模型原始输出常为转置存储），
# 使 demo/上传预测也能生成脑外壳
# v6：NIfTI 加载层统一转置为真实解剖轴序 [D=上下,H=前后,W=左右]；
#     世界坐标映射改为 (X=左右W, Y=上下D, Z=前后H)，3D 模型直立、平面语义归位
# v7：脑壳做凸包补全（后弃用——凸包把脑填成光滑实心蛋、抹平沟回，仍无法闭合颅顶）
# v8：脑壳恢复真实脑形态——降低阈值到 p50*0.12 保留完整脑实质（含颅顶/皮质），
#     移除凸包与连通域过滤，保留沟回细节；sigma 降至 0.7 提升细致度
# v9：新增可选"颅骨质感外壳"(skull) 结构——脑掩码膨胀出颅骨厚度再凸包填实闭合
# v10：skull 改为三轴椭球构造（脑顶部本就收窄，膨胀/凸包只能得"碗"状开口；
#      椭球保证顶部/底部闭合为圆弧顶，形似完整头骨）
# v11：skull 改为"脑组织膨胀 + 纵向放样闭合"头壳，更贴近真实头骨轮廓且保留细节；
#      并在 MRI 缺失/轴对齐失败时用 label 包围盒椭球兜底，保证颅骨总生成
_FORMAT_VERSION = 11
_build_lock = threading.Lock()


def _spacing_of(path: Path) -> tuple[float, float, float]:
    """读取体素间距 (D, H, W 三轴)；非 NIfTI 或读取失败回退各向同性 1mm"""
    if not str(path).lower().endswith(".nii.gz"):
        return (1.0, 1.0, 1.0)
    try:
        import nibabel as nib

        img = nib.load(str(path))
        zooms = img.header.get_zooms()[:3]
        result = tuple(float(z) if z and z > 0 else 1.0 for z in zooms)
        # 加载器已把数组转置为 (D,H,W)=(文件 Z,Y,X)，spacing 需同序反转保持对应
        return (result[2], result[1], result[0])
    except Exception as e:  # noqa: BLE001 - 头信息缺失不阻塞网格生成
        logger.warning("读取体素间距失败 %s: %s，回退 1mm", path.name, e)
        return (1.0, 1.0, 1.0)


def _cache_path(
    source: Path,
    spacing: tuple[float, float, float],
    downsample: int,
    mri_path: Path | None = None,
) -> Path:
    stat = source.stat()
    # 脑外壳依赖 MRI 文件，同一标签体带/不带 MRI 必须命中不同缓存，
    # 故将 MRI 文件的 mtime/大小一并纳入指纹（无 MRI 记为空串）。
    mri_sig = ""
    if mri_path is not None and mri_path.exists():
        ms = mri_path.stat()
        mri_sig = f"|mri:{ms.st_mtime_ns}:{ms.st_size}"
    raw = (
        f"{source.resolve()}|{stat.st_mtime_ns}|{stat.st_size}|{downsample}"
        f"|{spacing}|v{_FORMAT_VERSION}{mri_sig}"
    )
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
    return Path(settings.MESH_CACHE_DIR) / f"{digest}.bin"


def _pack_structure(
    meshes: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]],
    scale_xyz: tuple[float, float, float],
) -> tuple[list[dict], bytearray]:
    """将各区域网格转到世界坐标并打包为紧凑二进制段"""
    binary = bytearray()
    structs: list[dict] = []
    for region in REGIONS:
        mesh = meshes.get(region["key"])
        entry: dict = {
            "key": region["key"],
            "name": region["name"],
            "color": region["color"],
            "vertex_count": 0,
            "index_count": 0,
            "offsets": {"positions": 0, "normals": 0, "indices": 0},
            "centroid": None,
            "bbox": None,
        }
        if mesh is not None:
            verts, normals, faces = mesh
            # verts 列序为 (D,H,W)=（上下,前后,左右），映射到 three.js 世界坐标
            # (X=左右W, Y=上下D, Z=前后H)，真实"上"对齐场景 Y 轴，模型保持直立
            world = verts[:, [2, 0, 1]] * np.asarray(scale_xyz, dtype=np.float32)
            nrm = normals[:, [2, 0, 1]]
            centroid = world.mean(axis=0)
            entry.update(
                vertex_count=int(len(world)),
                index_count=int(len(faces)),
                centroid=[round(float(v), 2) for v in centroid],
                bbox=[
                    [round(float(v), 2) for v in world.min(axis=0)],
                    [round(float(v), 2) for v in world.max(axis=0)],
                ],
                offsets={
                    "positions": len(binary),
                    "normals": len(binary) + world.nbytes,
                    "indices": len(binary) + world.nbytes + nrm.nbytes,
                },
            )
            binary += world.tobytes()
            binary += nrm.tobytes()
            binary += faces.astype(np.uint32).tobytes()
        structs.append(entry)
    return structs, binary


def _brain_mask_of(mri: np.ndarray) -> np.ndarray:
    """MRI 强度 → 脑组织掩码（与 build_brain_mesh 同一阈值策略，用于对齐评分）"""
    data = np.asarray(mri, dtype=np.float32)
    positive = data[data > 0]
    if positive.size == 0:
        return np.zeros_like(data, dtype=bool)
    p50 = float(np.percentile(positive, 50))
    if p50 <= 0:
        return np.zeros_like(data, dtype=bool)
    mask = data > p50 * 0.35
    struct = ndimage.generate_binary_structure(3, 1)
    mask = ndimage.binary_closing(mask, structure=struct, iterations=2)
    return ndimage.binary_fill_holes(mask)


def _align_mri_to_label(mri: np.ndarray, label: np.ndarray) -> np.ndarray | None:
    """把 MRI 体数据对齐到标签体的轴序

    模型原始输出常以转置轴序存储（如标签 (240,155,240) vs MRI (240,240,155)）。
    逐一尝试 MRI 的轴置换，以“肿瘤体素落入脑掩码的比例”择优：
    正确对齐时肿瘤应几乎全部落在脑内，错位时会大量落到背景空气区。

    Returns:
        对齐后的 MRI（可能与原轴序不同）；无形状匹配或最佳重合率 < 50% 时返回 None
    """
    if mri.shape == label.shape:
        return mri
    if mri.ndim != 3 or label.ndim != 3 or sorted(mri.shape) != sorted(label.shape):
        return None

    tumor = label > 0
    if not tumor.any():
        return None
    total_tumor = int(tumor.sum())

    best: np.ndarray | None = None
    best_score = 0.0
    for perm in itertools.permutations(range(3)):
        cand = np.asarray(mri).transpose(perm)
        if cand.shape != label.shape:
            continue
        brain = _brain_mask_of(cand)
        score = float((tumor & brain).sum()) / total_tumor
        if score > best_score:
            best, best_score = cand, score

    if best is None or best_score < 0.5:
        logger.warning("MRI 轴置换对齐失败（最佳重合率 %.2f），跳过脑外壳", best_score)
        return None
    logger.info("MRI 已按轴置换对齐到标签体（肿瘤-脑重合率 %.1f%%）", best_score * 100)
    return best


def build_mesh_payload(
    volume_path: Path,
    downsample: int = 2,
    mri_path: Path | None = None,
) -> bytes:
    """构建（或命中缓存）某标签体的完整网格载荷

    Args:
        volume_path: 标签图文件绝对路径（.nii.gz / .npy）
        downsample: 网格降采样倍数，1 = 全分辨率
        mri_path: 可选 MRI 文件路径，提供时额外生成 brain 脑组织外壳结构；
                  None 时载荷中 brain 结构为空（前端按纯肿瘤网格展示）

    Returns:
        完整载荷字节（含 LMESH 魔数与 JSON 头）
    """
    volume_path = Path(volume_path)
    ds = max(1, min(4, int(downsample)))
    spacing = _spacing_of(volume_path)

    cache_file = _cache_path(volume_path, spacing, ds, mri_path)
    if cache_file.exists():
        try:
            payload = cache_file.read_bytes()
            if payload[:5] == _MAGIC:
                return payload
        except OSError:
            pass

    with _build_lock:
        # 双重检查：等待锁期间可能已被其他线程生成
        if cache_file.exists():
            try:
                payload = cache_file.read_bytes()
                if payload[:5] == _MAGIC:
                    return payload
            except OSError:
                pass

        t0 = time.time()
        volume = ensure_label_volume(_load_volume_cached(volume_path))
        shapes_dhw = [int(v) for v in volume.shape]

        # 脑组织外壳 + 颅骨质感外壳：脑壳仅当提供 MRI 时生成（失败静默跳过）；
        # 颅骨则尽量总生成：有 MRI 走"膨胀闭合头壳"，MRI 缺失/轴对齐失败时用 label 包围盒椭球兜底
        brain_mesh = None
        skull_mesh = None
        aligned = None
        if mri_path is not None:
            try:
                mri_volume = _load_volume_cached(Path(mri_path), loader=load_nifti_mri)
                aligned = _align_mri_to_label(mri_volume, volume)
            except Exception as e:  # noqa: BLE001 - MRI 加载失败不阻塞肿瘤网格
                logger.warning("加载 MRI 失败 %s: %s", mri_path, e)
        if aligned is not None:
            try:
                brain_mesh = build_brain_mesh(aligned, downsample=ds)
            except Exception as e:  # noqa: BLE001 - 脑壳失败不影响颅骨/肿瘤
                logger.warning("生成脑壳失败 %s: %s", mri_path, e)
            try:
                skull_mesh = build_skull_mesh(aligned, downsample=ds)
            except Exception as e:  # noqa: BLE001 - 颅骨失败走椭球兜底
                logger.warning("生成颅骨(膨胀闭合)失败 %s: %s", mri_path, e)
        else:
            logger.warning("MRI 轴对齐失败或缺失，用 label 包围盒生成颅骨兜底壳")
        if skull_mesh is None:
            try:
                skull_mesh = skull_from_bbox(volume, downsample=ds)
                if skull_mesh is not None:
                    logger.info("已生成颅骨兜底壳（label 包围盒椭球）")
            except Exception as e:  # noqa: BLE001 - 兜底失败则前端不显示颅骨
                logger.warning("颅骨兜底壳生成失败: %s", e)

        meshes: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        for region in REGIONS:
            if region["key"] == "brain":
                if brain_mesh is not None:
                    meshes["brain"] = brain_mesh
                continue
            if region["key"] == "skull":
                if skull_mesh is not None:
                    meshes["skull"] = skull_mesh
                continue
            mask = region_mask(volume, region["label"])
            mesh = build_region_mesh(mask, downsample=ds)
            if mesh is not None:
                meshes[region["key"]] = mesh

        # 缩放：降采样后一列坐标 ≈ ds 个原始体素；spacing 按 (D,H,W) 轴给出
        scale_dhw = tuple(s * ds for s in spacing)
        scale_xyz = (scale_dhw[2], scale_dhw[0], scale_dhw[1])  # 世界序 (W,D,H)

        structs, binary = _pack_structure(meshes, scale_xyz)

        # 种子切片提示：优先用 WT 质心所在的体素索引（保证落在肿瘤上），
        # 无肿瘤时回退体积中点。centroid 为世界坐标 (X=W左右, Y=D上下, Z=H前后)·spacing。
        wt = next((s for s in structs if s["key"] == "wt" and s["centroid"]), None)
        sd, sh, sw = spacing
        if wt and wt["centroid"]:
            cx, cy, cz = wt["centroid"]  # 世界序 (W,D,H)=(左右,上下,前后)
            hints = {
                "axial": min(max(int(round(cy / sd)), 0), shapes_dhw[0] - 1),
                "coronal": min(max(int(round(cz / sh)), 0), shapes_dhw[1] - 1),
                "sagittal": min(max(int(round(cx / sw)), 0), shapes_dhw[2] - 1),
            }
        else:
            hints = {
                "axial": shapes_dhw[0] // 2,
                "coronal": shapes_dhw[1] // 2,
                "sagittal": shapes_dhw[2] // 2,
            }

        header = {
            "version": 1,
            "dims": shapes_dhw,
            "spacing": list(spacing),
            "downsample": ds,
            "structures": structs,
            "hints": hints,
        }
        header_bytes = json.dumps(header, separators=(",", ":")).encode("utf-8")
        padded_len = (len(header_bytes) + 3) & ~3
        header_bytes = header_bytes.ljust(padded_len, b" ")

        payload = (
            _WIRE_MAGIC
            + struct.pack("<I", len(header_bytes))
            + header_bytes
            + bytes(binary)
        )

        cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_file.with_suffix(".tmp")
        tmp.write_bytes(payload)
        os.replace(tmp, cache_file)

        logger.info(
            "网格已生成 %s ds=%d (%.1fs, %.0fKB)",
            volume_path.name, ds, time.time() - t0, len(payload) / 1024,
        )
        return payload
