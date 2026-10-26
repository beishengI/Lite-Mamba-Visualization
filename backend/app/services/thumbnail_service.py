"""病例缩略图服务：MRI 轴位肿瘤层面 → 小尺寸 PNG（磁盘缓存）

性能约束：
- 不把整卷 MRI 放进 nifti_service 的体积缓存（50 例 × 35MB 会迅速吃满内存）；
  优先用 nibabel 只读取单个轴位切片，仅 GT 需要整卷以定位肿瘤最大层面。
- 生成过程用全局锁串行化，避免并发解压 NIfTI 造成内存/CPU 峰值；
  命中磁盘缓存时直接读文件，不进入锁。
"""

import hashlib
import io
import logging
import os
import re
import threading
from pathlib import Path

import numpy as np
from PIL import Image

from app.core.config import settings
from app.utils.nifti_reader import find_gt_for_case, find_mri_for_case, load_nifti_label

logger = logging.getLogger(__name__)

SUPPORTED_MODALITIES = {"t1n", "t1c", "t2f", "t2w"}
_MIN_SIZE, _MAX_SIZE = 32, 256
_FORMAT_VERSION = 2
_build_lock = threading.Lock()


def _stat_sig(path: Path | None) -> str:
    if path is None:
        return "missing"
    try:
        st = path.stat()
        return f"{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        return "missing"


def _cache_path(case_id: str, modality: str, size: int, mri_path: Path, gt_path: Path | None) -> tuple[Path, str]:
    raw = (
        f"{case_id}|{modality}|{size}|v{_FORMAT_VERSION}"
        f"|mri:{_stat_sig(mri_path)}|gt:{_stat_sig(gt_path)}"
    )
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    safe_id = re.sub(r"[^A-Za-z0-9_.-]", "_", case_id)
    return Path(settings.THUMBNAIL_CACHE_DIR) / f"{safe_id}_{digest}.png", digest


def _pick_axial_index(gt_path: Path | None) -> int | None:
    """取肿瘤面积最大的轴位层；无 GT/无肿瘤时返回 None（由上层用中间层）"""
    if gt_path is None:
        return None
    try:
        gt = load_nifti_label(gt_path)
        counts = (gt > 0).sum(axis=(1, 2))
        if counts.any():
            return int(np.argmax(counts))
    except Exception as e:  # noqa: BLE001 - 缩略图失败不应阻塞病例列表
        logger.warning("缩略图定位肿瘤层面失败 %s: %s", gt_path.name, e)
    return None


def _read_mri_slice(mri_path: Path, index: int | None) -> np.ndarray | None:
    """只解码一个轴位切片，避免整卷 35MB float32 常驻内存"""
    import nibabel as nib

    img = nib.load(str(mri_path))
    data = img.dataobj
    if len(img.shape) == 4:
        data = data[..., 0]
        native_z = img.shape[2]
    elif len(img.shape) == 3:
        native_z = img.shape[2]
    else:
        return None

    z = native_z // 2 if index is None else max(0, min(int(index), native_z - 1))
    # 项目加载器统一把原生 (X,Y,Z) 转置为 [D=Z,H=Y,W=X]；
    # 轴位层即原生 Z 层，转置成 (H,W) 后与 2D 视图方向一致
    sl = np.asarray(data[:, :, z], dtype=np.float32).T
    return sl


def _render_png(slice_2d: np.ndarray, size: int) -> bytes:
    p1, p99 = np.percentile(slice_2d, [1, 99])
    span = float(p99 - p1)
    if span > 0:
        arr = np.clip(slice_2d, p1, p99)
        arr = ((arr - p1) / span * 255.0).astype(np.uint8)
    else:
        arr = np.zeros(slice_2d.shape, dtype=np.uint8)

    # 按脑组织包围盒做方形裁切，让 96px 小图里的脑区尽量占满
    rows = np.where((arr > 10).any(axis=1))[0]
    cols = np.where((arr > 10).any(axis=0))[0]
    if rows.size and cols.size:
        h, w = arr.shape
        side = int(max(rows[-1] - rows[0] + 1, cols[-1] - cols[0] + 1) * 1.1)
        cy = (int(rows[0]) + int(rows[-1])) // 2
        cx = (int(cols[0]) + int(cols[-1])) // 2
        y0 = max(0, cy - side // 2)
        x0 = max(0, cx - side // 2)
        y1 = min(h, y0 + side)
        x1 = min(w, x0 + side)
        y0 = max(0, y1 - side)
        x0 = max(0, x1 - side)
        arr = arr[y0:y1, x0:x1]

    image = Image.fromarray(arr, mode="L")
    # 轻微提高暗部对比，让 96px 缩略图上的脑沟/病灶更可辨
    image = image.point(lambda v: int(min(255, (v / 255.0) ** 0.92 * 255)))
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _generate(case_id: str, modality: str, size: int, mri_path: Path, gt_path: Path | None) -> bytes | None:
    index = _pick_axial_index(gt_path)
    try:
        slice_2d = _read_mri_slice(mri_path, index)
        if slice_2d is None or slice_2d.size == 0:
            return None
        return _render_png(slice_2d, size)
    except Exception as e:  # noqa: BLE001 - 单例缩略图失败降级为编号占位
        logger.warning("生成缩略图失败 case=%s: %s", case_id, e)
        return None


def build_thumbnail(
    case_id: str,
    modality: str = "t1c",
    size: int = 96,
) -> tuple[bytes, str] | None:
    """返回 (PNG 字节, ETag 摘要)；病例无 MRI 时返回 None

    命中磁盘缓存时不加锁、不读 NIfTI；冷启动生成由全局锁串行化。
    """
    modality = modality.lower()
    if modality not in SUPPORTED_MODALITIES:
        return None
    size = max(_MIN_SIZE, min(_MAX_SIZE, int(size)))

    mri_path = find_mri_for_case(case_id, modality)
    if mri_path is None:
        return None
    gt_path = find_gt_for_case(case_id)
    cache_file, digest = _cache_path(case_id, modality, size, mri_path, gt_path)

    try:
        if cache_file.exists():
            return cache_file.read_bytes(), digest
    except OSError:
        pass

    with _build_lock:
        try:
            if cache_file.exists():
                return cache_file.read_bytes(), digest
        except OSError:
            pass

        png = _generate(case_id, modality, size, mri_path, gt_path)
        if png is None:
            return None

        cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_file.with_suffix(".tmp")
        try:
            tmp.write_bytes(png)
            os.replace(tmp, cache_file)
        except OSError as e:
            logger.warning("写入缩略图缓存失败 %s: %s", cache_file, e)
        return png, digest
