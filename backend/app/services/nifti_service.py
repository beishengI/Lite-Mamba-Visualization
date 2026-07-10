"""NIfTI / npy 标签图处理 Service（懒加载，逐切片读取，兼容双数据源）"""

import logging
import time
from pathlib import Path

import numpy as np

from app.core.config import settings
from app.utils.npy_reader import extract_slice, load_labelmap as _load_npy_labelmap
from app.utils.nifti_reader import (
    find_gt_for_case,
    find_mri_for_case,
    load_nifti_label,
    load_nifti_mri,
)

logger = logging.getLogger(__name__)


def _is_nii_gz(path_str: str) -> bool:
    """判断路径是否指向 .nii.gz 文件"""
    return path_str.rstrip().lower().endswith(".nii.gz")


def _load_volume(full_path: Path) -> np.ndarray:
    """根据文件扩展名分发加载逻辑：.npy → np.load，.nii.gz → nibabel

    Args:
        full_path: 文件的绝对路径

    Returns:
        3D np.ndarray, dtype int32
    """
    if _is_nii_gz(str(full_path)):
        return load_nifti_label(full_path)
    return _load_npy_labelmap(full_path)


# 体积缓存：路径 -> (volume, timestamp)
_volume_cache: dict[str, tuple[np.ndarray, float]] = {}
_CACHE_TTL = 300  # 5分钟


def _load_volume_cached(full_path: Path, loader=None) -> np.ndarray:
    """带 TTL 的体积缓存，避免重复加载 .nii.gz 文件

    Args:
        full_path: 文件的绝对路径
        loader: 可选的自定义加载函数，用于非标准格式（如 MRI float 数据）
    """
    key = str(full_path)
    now = time.time()
    if key in _volume_cache:
        volume, ts = _volume_cache[key]
        if now - ts < _CACHE_TTL:
            return volume
    volume = loader(full_path) if loader is not None else _load_volume(full_path)
    _volume_cache[key] = (volume, now)
    # 清理过期缓存
    if len(_volume_cache) > 50:
        expired = [k for k, (_, ts) in _volume_cache.items() if now - ts >= _CACHE_TTL]
        for k in expired:
            del _volume_cache[k]
        # 如果仍有太多，全部清空
        if len(_volume_cache) > 50:
            _volume_cache.clear()
    return volume


def get_labelmap_path(relative_path: str) -> Path:
    """将相对路径解析为绝对路径，兼容 .npy（context/）和 .nii.gz（prediction_results/）

    规则：
      - 已经是绝对路径 → 直接使用
      - 以 .nii.gz 结尾 → 基于 PREDICTION_RESULTS_DIR
      - 其它（.npy 等）→ 基于 CONTEXT_DIR（去除 'context/' 前缀）
    """
    p = Path(relative_path)
    if p.is_absolute():
        return p
    if _is_nii_gz(relative_path):
        return Path(settings.PREDICTION_RESULTS_DIR) / relative_path
    # 默认：context/ 下的 .npy
    return Path(settings.CONTEXT_DIR) / relative_path.replace("context/", "")


def load_and_slice(
    npy_path: str,
    plane: str = "axial",
    index: int = 64,
    case_id: str | None = None,
    modality: str = "t1c",
) -> dict:
    """加载 prediction 标签图并提取指定切片，按需懒加载 GT 和 MRI

    仅在提供 case_id 时才加载真实标签 NIfTI 文件，且只加载一次。

    Args:
        npy_path: prediction npy 文件的相对路径
        plane: 切面 axial/sagittal/coronal
        index: 切片索引
        case_id: 可选的病例ID，用于查找真实标签和 MRI 影像
        modality: MRI 模态，如 t1n/t1c/t2f/t2w，默认 t1c

    Returns:
        dict with keys: prediction, ground_truth, mri, total_slices
    """
    # 加载 prediction（始终需要）—— 自动分发 .npy / .nii.gz
    full_path = get_labelmap_path(npy_path)
    volume = _load_volume_cached(full_path)

    pred_slice = extract_slice(volume, plane, index)
    total_slices = _get_total_slices(volume, plane)

    # 懒加载 GT：仅在提供 case_id 时才查找并加载（使用缓存避免重复磁盘 I/O）
    # 默认返回与 prediction 同形状的全零二维数组，确保前端画布尺寸正确
    gt_slice = np.zeros_like(pred_slice)
    if case_id:
        gt_path = find_gt_for_case(case_id)
        if gt_path is not None:
            try:
                gt_volume = _load_volume_cached(gt_path)
                gt_slice = extract_slice(gt_volume, plane, index)
                logger.debug("已加载 GT: %s plane=%s index=%d", gt_path, plane, index)
            except Exception as e:
                logger.warning("加载 GT 文件失败 %s: %s", gt_path, e)
                gt_slice = np.zeros_like(pred_slice)

    # 懒加载 MRI 影像：仅在提供 case_id 和 modality 时才加载
    mri_slice = None
    if case_id and modality:
        mri_path = find_mri_for_case(case_id, modality)
        if mri_path is not None:
            try:
                mri_volume = _load_volume_cached(mri_path, loader=load_nifti_mri)
                # shape 对齐检查
                if mri_volume.shape != volume.shape:
                    logger.warning(
                        "MRI shape %s != label shape %s for %s",
                        mri_volume.shape, volume.shape, case_id,
                    )
                else:
                    mri_slice = extract_slice(mri_volume, plane, index)
                    # 归一化到 0-255 uint8
                    p1, p99 = np.percentile(mri_slice, [1, 99])
                    mri_slice = np.clip(mri_slice, p1, p99)
                    if p99 - p1 > 0:
                        mri_slice = ((mri_slice - p1) / (p99 - p1) * 255).astype(np.uint8)
                    else:
                        mri_slice = np.zeros_like(mri_slice, dtype=np.uint8)
            except Exception as e:
                logger.warning("加载 MRI 文件失败 %s: %s", mri_path, e)
                mri_slice = None

    return {
        "prediction": pred_slice.tolist(),
        "ground_truth": gt_slice.tolist(),  # 始终返回 2D 数组
        "mri": mri_slice.tolist() if mri_slice is not None else [],
        "total_slices": total_slices,
    }


def load_prediction_slice(
    npy_path: str,
    plane: str = "axial",
    index: int = 64,
    case_id: str | None = None,
    modality: str = "t1c",
) -> dict:
    """从 TEMP_PREDICTION_DIR 加载临时推理结果的单个切片

    Args:
        npy_path: 相对于 TEMP_PREDICTION_DIR 的 npy 文件路径
        plane: 切面
        index: 切片索引
        case_id: 可选的病例ID，用于查找真实标签和 MRI 影像
        modality: MRI 模态，如 t1n/t1c/t2f/t2w，默认 t1c

    Returns:
        dict with keys: prediction, ground_truth, mri, total_slices
    """
    full_path = Path(settings.TEMP_PREDICTION_DIR) / npy_path
    volume = _load_volume_cached(full_path)

    pred_slice = extract_slice(volume, plane, index)
    total_slices = _get_total_slices(volume, plane)

    gt_slice = np.zeros_like(pred_slice)
    if case_id:
        gt_path = find_gt_for_case(case_id)
        if gt_path is not None:
            try:
                gt_volume = _load_volume_cached(gt_path)
                gt_slice = extract_slice(gt_volume, plane, index)
            except Exception as e:
                logger.warning("加载 GT 文件失败 %s: %s", gt_path, e)
                gt_slice = np.zeros_like(pred_slice)

    # 懒加载 MRI 影像
    mri_slice = None
    if case_id and modality:
        mri_path = find_mri_for_case(case_id, modality)
        if mri_path is not None:
            try:
                mri_volume = _load_volume_cached(mri_path, loader=load_nifti_mri)
                if mri_volume.shape != volume.shape:
                    logger.warning(
                        "MRI shape %s != label shape %s for %s",
                        mri_volume.shape, volume.shape, case_id,
                    )
                else:
                    mri_slice = extract_slice(mri_volume, plane, index)
                    p1, p99 = np.percentile(mri_slice, [1, 99])
                    mri_slice = np.clip(mri_slice, p1, p99)
                    if p99 - p1 > 0:
                        mri_slice = ((mri_slice - p1) / (p99 - p1) * 255).astype(np.uint8)
                    else:
                        mri_slice = np.zeros_like(mri_slice, dtype=np.uint8)
            except Exception as e:
                logger.warning("加载 MRI 文件失败 %s: %s", mri_path, e)
                mri_slice = None

    return {
        "prediction": pred_slice.tolist(),
        "ground_truth": gt_slice.tolist(),  # 始终返回 2D 数组
        "mri": mri_slice.tolist() if mri_slice is not None else [],
        "total_slices": total_slices,
    }


def _get_total_slices(volume: np.ndarray, plane: str) -> int:
    """根据切面方向返回总切片数"""
    if plane == "axial":
        return volume.shape[0]
    elif plane == "sagittal":
        return volume.shape[2]
    elif plane == "coronal":
        return volume.shape[1]
    return volume.shape[0]
