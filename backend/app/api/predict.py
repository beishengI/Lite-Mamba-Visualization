"""推理 API 端点"""

import io
import re
from pathlib import Path

import numpy as np
from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import StreamingResponse

from app.schemas.schemas import (
    PredictionSliceResponse,
    PredictionStatusResponse,
    PredictionUploadResponse,
)
from app.services.inference_service import inference_service
from app.services.mesh_service import build_mesh_payload
from app.utils.nifti_reader import find_gt_for_case, find_mri_for_case, load_nifti_label, load_nifti_mri
from app.utils.mesh_builder import ensure_label_volume
from app.utils.npy_reader import extract_slice, load_labelmap
from app.services.nifti_service import _load_volume_cached

router = APIRouter(prefix="/api/predict", tags=["predict"])


@router.post("/upload", response_model=PredictionUploadResponse)
async def upload_prediction(file: UploadFile = File(...)):
    """上传样例文件并触发推理"""
    # 验证文件扩展名
    filename = file.filename or "unknown"
    if not (filename.endswith(".nii.gz") or filename.endswith(".npz")):
        raise HTTPException(
            status_code=400,
            detail="不支持的文件格式，请上传 .nii.gz 或 .npz 文件",
        )

    # 读取文件内容
    file_content = await file.read()

    # 调用推理服务
    prediction_id = await inference_service.run_inference(file_content, filename)

    return PredictionUploadResponse(
        prediction_id=prediction_id,
        case_name=filename,
        status="pending",
        message="推理任务已创建，请查询状态获取进度",
    )


@router.get("/status/{prediction_id}", response_model=PredictionStatusResponse)
async def get_prediction_status(prediction_id: str):
    """查询推理状态"""
    status = inference_service.get_status(prediction_id)

    if status["status"] == "not_found":
        raise HTTPException(
            status_code=404,
            detail=f"推理任务不存在: {prediction_id}",
        )

    return PredictionStatusResponse(
        prediction_id=prediction_id,
        status=status["status"],
        progress=status["progress"],
        message=status["message"],
        stats=status["stats"],
    )


@router.get("/result/{prediction_id}/slice", response_model=PredictionSliceResponse)
async def get_prediction_slice(
    prediction_id: str,
    plane: str = Query("axial", description="切片平面: axial, sagittal, coronal"),
    index: int = Query(64, ge=0, description="切片索引"),
    modality: str = Query("t1c", description="MRI 模态: t1n/t1c/t2f/t2w"),
):
    """获取推理结果的切片数据"""
    import logging
    logger = logging.getLogger(__name__)

    # 获取结果路径
    result_path = inference_service.get_result_path(prediction_id)
    if not result_path:
        raise HTTPException(
            status_code=404,
            detail=f"推理结果不存在或未完成: {prediction_id}",
        )

    # 加载标签图（自动检测 .nii.gz / .npy 双格式）
    result_path = Path(result_path)
    try:
        if result_path.name.endswith(".nii.gz"):
            volume = load_nifti_label(result_path)
        else:
            volume = load_labelmap(result_path)
    except Exception as e:
        logger.exception("加载标签图失败: %s", result_path)
        raise HTTPException(status_code=500, detail=f"标签图加载失败: {e}")

    # 获取总切片数
    if plane == "axial":
        total_slices = volume.shape[0]
    elif plane == "sagittal":
        total_slices = volume.shape[2]
    elif plane == "coronal":
        total_slices = volume.shape[1]
    else:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的平面: {plane}",
        )

    # 验证索引
    if index >= total_slices:
        index = total_slices - 1

    # 提取切片
    slice_data = extract_slice(volume, plane, index)

    # 尝试加载真实标签 (ground_truth) 和 MRI 影像
    gt_slice = np.zeros_like(slice_data)
    mri_slice_list = []
    try:
        # 从 inference_service 获取原始文件名，推断 case_id
        filename = inference_service.predictions.get(prediction_id, {}).get("filename", "")
        # 从文件名提取 case_id，如 BraTS-GLI-00002-000.nii.gz → BraTS-GLI-00002-000
        match = re.search(r"(BraTS-GLI-\d+-\d+)", filename)
        if match:
            case_id = match.group(1)
            gt_path = find_gt_for_case(case_id)
            if gt_path is not None:
                gt_volume = _load_volume_cached(gt_path)
                gt_slice = extract_slice(gt_volume, plane, index)
            # 加载 MRI 影像底图（归一化到 0-255 uint8）
            if modality:
                try:
                    mri_path = find_mri_for_case(case_id, modality)
                    if mri_path is not None:
                        mri_volume = _load_volume_cached(mri_path, loader=load_nifti_mri)
                        if mri_volume.shape == volume.shape:
                            mri_slice = extract_slice(mri_volume, plane, index)
                            p1, p99 = np.percentile(mri_slice, [1, 99])
                            mri_slice = np.clip(mri_slice, p1, p99)
                            if p99 - p1 > 0:
                                mri_slice = ((mri_slice - p1) / (p99 - p1) * 255).astype(np.uint8)
                            else:
                                mri_slice = np.zeros_like(mri_slice, dtype=np.uint8)
                            mri_slice_list = mri_slice.tolist()
                except Exception as e:
                    logger.warning("加载 MRI 影像失败 case=%s modality=%s: %s", case_id, modality, e)
                    mri_slice_list = []
    except Exception as e:
        logger.warning("加载 ground truth 失败: %s", e)
        # 加载失败时保持全零数组
        gt_slice = np.zeros_like(slice_data)

    return PredictionSliceResponse(
        prediction_id=prediction_id,
        plane=plane,
        index=index,
        total_slices=total_slices,
        prediction=slice_data.tolist(),
        ground_truth=gt_slice.tolist(),
        mri=mri_slice_list,
    )


@router.get("/result/{prediction_id}/mesh")
def get_prediction_mesh(
    prediction_id: str,
    downsample: int = Query(2, ge=1, le=4, description="网格降采样倍数，1 为全分辨率"),
):
    """获取推理结果的 3D 表面网格（自定义 LMESH 二进制载荷）"""
    result_path = inference_service.get_result_path(prediction_id)
    if not result_path:
        raise HTTPException(status_code=404, detail=f"推理结果不存在或未完成: {prediction_id}")

    volume_path = Path(result_path)
    if not volume_path.exists():
        raise HTTPException(status_code=404, detail=f"推理结果文件不存在: {result_path}")

    # 演示病例/演示上传的 meta 中记录了来源病例 ID，可找到对应 MRI 生成脑组织外壳；
    # 用户上传的纯预测结果无病例来源，保持无外壳的纯肿瘤网格。
    mri_path = None
    pred_meta = inference_service.predictions.get(prediction_id, {})
    case_id = pred_meta.get("case_id")
    if not case_id and pred_meta.get("is_demo"):
        case_id = prediction_id  # 兼容旧 meta：演示病例名即病例 ID
    if case_id:
        mri_path = find_mri_for_case(case_id, "t1c")

    try:
        payload = build_mesh_payload(volume_path, downsample=downsample, mri_path=mri_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"网格生成失败: {e}")

    return Response(
        content=payload,
        media_type="application/octet-stream",
        headers={"X-Mesh-Prediction-Id": prediction_id},
    )


@router.get("/demo-cases")
async def get_demo_cases(
    keyword: str | None = Query(None, description="按病例名搜索的关键字"),
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(50, ge=1, le=200, description="每页条数，默认 50，最大 200"),
):
    """获取可用的预计算演示病例列表（支持分页与搜索）"""
    result = inference_service.get_demo_cases(
        keyword=keyword, page=page, page_size=page_size
    )
    return result


# ===== 推理结果下载 =====


def _load_prediction_volume(prediction_id: str) -> np.ndarray:
    """加载推理结果的 3D 标签体数据。

    Raises HTTPException when not found or invalid.
    """
    result_path = inference_service.get_result_path(prediction_id)
    if not result_path:
        raise HTTPException(
            status_code=404,
            detail=f"推理结果不存在或未完成: {prediction_id}",
        )

    result_path = Path(result_path)
    if result_path.name.endswith(".nii.gz"):
        volume = load_nifti_label(result_path)
    else:
        volume = load_labelmap(result_path)
    # 预测结果目录中可能存放模型原始 5D one-hot 输出（如演示病例），
    # 统一归一化为 3D 标签体，保证切片/快照/网格等下游一致可用。
    return ensure_label_volume(volume)


@router.get("/result/{prediction_id}/download/nii")
async def download_prediction_nii(prediction_id: str):
    """下载推理结果标签图 (.nii.gz)"""
    volume = _load_prediction_volume(prediction_id)

    # 用 nibabel 在内存中打包成 .nii.gz
    import nibabel as nib

    # 使用 4x4 单位仿射，保证普通影像查看器能正确打开
    affine = np.eye(4, dtype=np.float32)
    nii_img = nib.Nifti1Image(volume.astype(np.int16), affine)
    buf = io.BytesIO()
    nii_img.to_stream(buf, format="gzip")
    buf.seek(0)

    filename = f"prediction_{prediction_id}.nii.gz"
    return StreamingResponse(
        buf,
        media_type="application/gzip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/result/{prediction_id}/download/stats")
async def download_prediction_stats(prediction_id: str):
    """下载推理结果统计 (.csv)"""
    status = inference_service.get_status(prediction_id)

    if status["status"] == "not_found":
        raise HTTPException(
            status_code=404,
            detail=f"推理任务不存在: {prediction_id}",
        )

    if status["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"推理尚未完成，当前状态: {status['status']}",
        )

    stats = status.get("stats") or {}
    meta = inference_service.predictions.get(prediction_id, {})
    filename = meta.get("filename", prediction_id)
    is_demo = meta.get("is_demo", False)

    rows = [
        ["field", "value", "description"],
        ["prediction_id", prediction_id, "推理任务 ID"],
        ["source_filename", filename, "上传或所选病例的文件名"],
        ["is_demo", str(is_demo), "是否为演示模式（无真实模型推理）"],
        ["status", status["status"], "推理状态"],
        ["tc_voxels", str(stats.get("tc_voxels", 0)), "肿瘤核心 (TC) 体素数"],
        ["wt_voxels", str(stats.get("wt_voxels", 0)), "全肿瘤 (WT) 体素数"],
        ["et_voxels", str(stats.get("et_voxels", 0)), "增强肿瘤 (ET) 体素数"],
        ["tc_ratio", f"{stats.get('tc_ratio', 0.0):.6f}", "TC 占总体素比例"],
        ["wt_ratio", f"{stats.get('wt_ratio', 0.0):.6f}", "WT 占总体素比例"],
        ["et_ratio", f"{stats.get('et_ratio', 0.0):.6f}", "ET 占总体素比例"],
    ]

    # 用 csv 模块确保转义正确
    import csv

    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerows(rows)
    csv_bytes = buf.getvalue().encode("utf-8-sig")  # BOM 兼容 Excel

    out = io.BytesIO(csv_bytes)
    out.seek(0)
    fn = f"prediction_{prediction_id}_stats.csv"
    return StreamingResponse(
        out,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{fn}"',
        },
    )


def render_prediction_snapshot(
    prediction_id: str,
    plane: str = "axial",
    index: int | None = None,
    modality: str = "t1c",
) -> tuple[io.BytesIO, int]:
    """渲染单切片快照 PNG（MRI 底图 + 分割叠加），返回 (PNG 字节流, 实际切片索引)

    供下载端点与 AI 切片解读端点共用。
    """
    volume = _load_prediction_volume(prediction_id)

    if plane not in ("axial", "sagittal", "coronal"):
        raise HTTPException(status_code=400, detail=f"不支持的平面: {plane}")

    if plane == "axial":
        total = volume.shape[0]
    elif plane == "sagittal":
        total = volume.shape[2]
    else:
        total = volume.shape[1]

    if index is None or index >= total:
        index = total // 2

    pred_slice = extract_slice(volume, plane, index)

    # 尝试加载 MRI 底图
    mri_slice = None
    try:
        meta = inference_service.predictions.get(prediction_id, {})
        filename = meta.get("filename", "")
        match = re.search(r"(BraTS-GLI-\d+-\d+)", filename)
        if match:
            case_id = match.group(1)
            mri_path = find_mri_for_case(case_id, modality)
            if mri_path is not None:
                mri_volume = _load_volume_cached(mri_path, loader=load_nifti_mri)
                if mri_volume.shape == volume.shape:
                    mri_slice = extract_slice(mri_volume, plane, index)
                    p1, p99 = np.percentile(mri_slice, [1, 99])
                    mri_slice = np.clip(mri_slice, p1, p99)
                    if p99 - p1 > 0:
                        mri_slice = (
                            (mri_slice - p1) / (p99 - p1) * 255
                        ).astype(np.uint8)
    except Exception:
        mri_slice = None

    # 用 PIL 渲染 PNG
    try:
        from PIL import Image
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="服务器缺少 Pillow，无法生成 PNG",
        )

    h, w = pred_slice.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)

    if mri_slice is not None:
        # MRI 灰度底图
        rgba[:, :, 0] = mri_slice
        rgba[:, :, 1] = mri_slice
        rgba[:, :, 2] = mri_slice
    else:
        # 无 MRI：用浅米色底
        rgba[:, :, 0] = 250
        rgba[:, :, 1] = 249
        rgba[:, :, 2] = 247

    rgba[:, :, 3] = 255

    # 颜色映射（与前端一致）
    label_colors = {
        1: (176, 52, 30),    # NCR/NET
        2: (47, 122, 62),    # Edema
        3: (40, 86, 160),    # ET
    }

    alpha = 0.55
    for label, color in label_colors.items():
        mask = pred_slice == label
        if not mask.any():
            continue
        for c in range(3):
            rgba[:, :, c] = np.where(
                mask,
                (rgba[:, :, c] * (1 - alpha) + color[c] * alpha).astype(np.uint8),
                rgba[:, :, c],
            )

    # 旋转到自然方向（axial/sagittal/coronal 显示习惯）
    # axial: transpose；sagittal/coronal: 翻转上下
    if plane == "axial":
        rgba = np.transpose(rgba, (1, 0, 2))
    else:
        rgba = np.flipud(rgba)

    img = Image.fromarray(rgba, mode="RGBA")
    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    out.seek(0)
    return out, index


@router.get("/result/{prediction_id}/download/snapshot")
async def download_prediction_snapshot(
    prediction_id: str,
    plane: str = Query("axial", description="切片平面: axial, sagittal, coronal"),
    index: int | None = Query(None, ge=0, description="切片索引，默认中间切片"),
    modality: str = Query("t1c", description="MRI 模态: t1n/t1c/t2f/t2w"),
):
    """下载单一切片的快照 PNG（含 MRI 底图 + 分割叠加）"""
    out, index = render_prediction_snapshot(prediction_id, plane, index, modality)

    fn = f"prediction_{prediction_id}_{plane}_{index}.png"
    return StreamingResponse(
        out,
        media_type="image/png",
        headers={
            "Content-Disposition": f'attachment; filename="{fn}"',
        },
    )
