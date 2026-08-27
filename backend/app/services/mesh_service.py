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
import json
import logging
import os
import struct
import threading
import time
from pathlib import Path

import numpy as np

from app.core.config import settings
from app.services.nifti_service import _load_volume_cached
from app.utils.mesh_builder import REGIONS, build_region_mesh, ensure_label_volume, region_mask

logger = logging.getLogger(__name__)

_MAGIC = b"LMESH"
# 线格式：8 字节魔数 | uint32LE JSON 实际长度 | JSON 补空格至 4 字节对齐 | 二进制段。
# 对齐保证前端可直接以 binary_start 为基址创建 Float32Array 视图（JS 要求字节偏移按元素对齐）。
_WIRE_MAGIC = b"LMESH\x00\x00\x00"
# v3：hints 改由 WT 质心推导（旧版为体积中点，可能落在无肿瘤的空气层）
_FORMAT_VERSION = 3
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
        return (result[0], result[1], result[2])
    except Exception as e:  # noqa: BLE001 - 头信息缺失不阻塞网格生成
        logger.warning("读取体素间距失败 %s: %s，回退 1mm", path.name, e)
        return (1.0, 1.0, 1.0)


def _cache_path(source: Path, spacing: tuple[float, float, float], downsample: int) -> Path:
    stat = source.stat()
    raw = (
        f"{source.resolve()}|{stat.st_mtime_ns}|{stat.st_size}|{downsample}"
        f"|{spacing}|v{_FORMAT_VERSION}"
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
            # verts 列序为 (D,H,W)，翻转为世界坐标 (W,H,D) 再按轴缩放
            world = verts[:, ::-1] * np.asarray(scale_xyz, dtype=np.float32)
            nrm = normals[:, ::-1]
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


def build_mesh_payload(volume_path: Path, downsample: int = 2) -> bytes:
    """构建（或命中缓存）某标签体的完整网格载荷

    Args:
        volume_path: 标签图文件绝对路径（.nii.gz / .npy）
        downsample: 网格降采样倍数，1 = 全分辨率

    Returns:
        完整载荷字节（含 LMESH 魔数与 JSON 头）
    """
    volume_path = Path(volume_path)
    ds = max(1, min(4, int(downsample)))
    spacing = _spacing_of(volume_path)

    cache_file = _cache_path(volume_path, spacing, ds)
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

        meshes: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        for region in REGIONS:
            mask = region_mask(volume, region["label"])
            mesh = build_region_mesh(mask, downsample=ds)
            if mesh is not None:
                meshes[region["key"]] = mesh

        # 缩放：降采样后一列坐标 ≈ ds 个原始体素；spacing 按 (D,H,W) 轴给出
        scale_dhw = tuple(s * ds for s in spacing)
        scale_xyz = (scale_dhw[2], scale_dhw[1], scale_dhw[0])  # 世界序 (W,H,D)

        structs, binary = _pack_structure(meshes, scale_xyz)

        # 种子切片提示：优先用 WT 质心所在的体素索引（保证落在肿瘤上），
        # 无肿瘤时回退体积中点。centroid 为世界坐标 (X=W, Y=H, Z=D)·spacing。
        wt = next((s for s in structs if s["key"] == "wt" and s["centroid"]), None)
        sd, sh, sw = spacing
        if wt and wt["centroid"]:
            cx, cy, cz = wt["centroid"]
            hints = {
                "axial": min(max(int(round(cz / sd)), 0), shapes_dhw[0] - 1),
                "coronal": min(max(int(round(cy / sh)), 0), shapes_dhw[1] - 1),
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
