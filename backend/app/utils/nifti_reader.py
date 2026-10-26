"""NIfTI 真实标签文件读取工具（懒加载，按需读取单个文件）"""

import logging
from pathlib import Path

import numpy as np

from app.core.config import settings
from app.utils.mesh_builder import ensure_label_volume

logger = logging.getLogger(__name__)


def _align_axes_to_dhw(data: np.ndarray) -> np.ndarray:
    """把 3D 体数据轴序对齐为项目语义 [D=上下, H=前后, W=左右]

    BraTS 各数据源的轴序以"尺寸唯一的轴"（240/240/155 中的 155，即上下 Z）位置区分：
      - 居末位：原生 (X,Y,Z)（GT / MRI / *_labelmap 预测）→ 转置 (2,1,0)
      - 居中：训练管线多通道预测归一化后的 (H,D,W) → 转置 (1,0,2)
      - 居首位：视为已是 [D,H,W]，原样返回；三轴同尺寸无法判断时沿用原生约定
    """
    if data.ndim != 3:
        return data
    shape = data.shape
    if shape[0] != shape[1] and shape[0] != shape[2]:
        return data  # 奇数尺寸轴居首，D 已就位
    if shape[1] != shape[0] and shape[1] != shape[2]:
        return np.transpose(data, (1, 0, 2))  # (H,D,W) → (D,H,W)
    return np.transpose(data, (2, 1, 0))  # 原生 (X,Y,Z) → (D,H,W)


def load_nifti_label(path: Path) -> np.ndarray:
    """使用 nibabel 加载单个 -seg.nii.gz 文件，返回 3D 整数数组（值 0-3）

    仅在需要时调用，不会批量加载整个数据集。
    兼容训练管线的多通道预测输出（5D 嵌套区域图，如 [240,155,3,1,240]）：
    经 ensure_label_volume 解码通道语义后统一对齐 [D,H,W]。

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

    # 多通道预测输出（4D one-hot / 5D 嵌套区域）先归一化为 3D 0-3 标签，
    # 空间轴序保持文件原生，再统一对齐；原生 3D 文件不受影响
    if data.ndim > 3:
        data = ensure_label_volume(data)

    # BraTS 原生数组轴序为 (左右X, 前后Y, 上下Z)，而项目语义 [D,H,W] 约定
    # D=上下(axial)、H=前后(coronal)、W=左右(sagittal)，统一转置后
    # 使切片/网格/统计全链路的平面语义与真实解剖一致
    return _align_axes_to_dhw(data)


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

    # 与 load_nifti_label 同步转置为 [D=上下, H=前后, W=左右]（见该函数注释）
    return np.transpose(data, (2, 1, 0))
