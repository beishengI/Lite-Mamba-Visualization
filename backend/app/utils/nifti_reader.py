"""NIfTI 真实标签文件读取工具（懒加载，按需读取单个文件）"""

import logging
from pathlib import Path

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


def load_nifti_label(path: Path) -> np.ndarray:
    """使用 nibabel 加载单个 -seg.nii.gz 文件，返回 3D 整数数组（值 0-3）

    仅在需要时调用，不会批量加载整个数据集。

    Args:
        path: .nii.gz 文件路径

    Returns:
        3D np.ndarray, dtype int32, 值 0-3

    Raises:
        FileNotFoundError: 文件不存在
    """
    import nibabel as nib

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"NIfTI 标签文件不存在: {path}")

    img = nib.load(str(path))
    data = np.asarray(img.dataobj, dtype=np.int32)

    # 确保是 3D
    if data.ndim == 4:
        data = np.squeeze(data, axis=-1)

    return data


def find_gt_for_case(case_id: str) -> Path | None:
    """根据病例ID在 GROUND_TRUTH_DIR 中查找对应的 -seg.nii.gz 文件

    预期目录结构:
        GROUND_TRUTH_DIR/BraTS-GLI-XXXXX-XXX/BraTS-GLI-XXXXX-XXX-seg.nii.gz

    Args:
        case_id: 病例ID，如 "BraTS-GLI-00002-000"

    Returns:
        找到的 Path，未找到返回 None
    """
    gt_dir = Path(settings.GROUND_TRUTH_DIR)
    if not gt_dir.exists():
        logger.warning("GROUND_TRUTH_DIR 不存在: %s", gt_dir)
        return None

    case_dir = gt_dir / case_id
    seg_file = case_dir / f"{case_id}-seg.nii.gz"

    if seg_file.exists():
        return seg_file

    logger.debug("未找到 GT 文件: %s", seg_file)
    return None


def find_mri_for_case(case_id: str, modality: str = "t1c") -> Path | None:
    """根据病例ID在 GROUND_TRUTH_DIR 中查找对应的 MRI 模态文件

    预期目录结构:
        GROUND_TRUTH_DIR/BraTS-GLI-XXXXX-XXX/BraTS-GLI-XXXXX-XXX-{modality}.nii.gz

    Args:
        case_id: 病例ID，如 "BraTS-GLI-00002-000"
        modality: MRI 模态，如 t1n/t1c/t2f/t2w，默认 t1c

    Returns:
        找到的 Path，未找到返回 None
    """
    gt_dir = Path(settings.GROUND_TRUTH_DIR)
    if not gt_dir.exists():
        logger.warning("GROUND_TRUTH_DIR 不存在: %s", gt_dir)
        return None

    case_dir = gt_dir / case_id
    mri_file = case_dir / f"{case_id}-{modality}.nii.gz"

    if mri_file.exists():
        return mri_file

    logger.debug("未找到 MRI 文件: %s", mri_file)
    return None


def load_nifti_mri(path: Path) -> np.ndarray:
    """使用 nibabel 加载单个 MRI 模态 .nii.gz 文件，返回 3D 浮点数组

    MRI 数据为浮点强度值（非整数标签），返回 float32。
    轴处理逻辑与 load_nifti_label 保持一致。

    Args:
        path: .nii.gz 文件路径

    Returns:
        3D np.ndarray, dtype float32

    Raises:
        FileNotFoundError: 文件不存在
    """
    import nibabel as nib

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"MRI 文件不存在: {path}")

    img = nib.load(str(path))
    data = np.asarray(img.dataobj, dtype=np.float32)

    # 确保是 3D
    if data.ndim == 4:
        data = np.squeeze(data, axis=-1)

    return data
