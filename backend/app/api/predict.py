"""推理 API 端点"""

import re
from pathlib import Path

import numpy as np
from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.schemas.schemas import (
    PredictionSliceResponse,
    PredictionStatusResponse,
    PredictionUploadResponse,
)
from app.services.inference_service import inference_service
from app.utils.nifti_reader import find_gt_for_case, find_mri_for_case, load_nifti_label, load_nifti_mri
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
    # 获取结果路径
    result_path = inference_service.get_result_path(prediction_id)
    if not result_path:
        raise HTTPException(
            status_code=404,
            detail=f"推理结果不存在或未完成: {prediction_id}",
        )

    # 加载标签图（自动检测 .nii.gz / .npy 双格式）
    result_path = Path(result_path)
    if result_path.name.endswith(".nii.gz"):
        volume = load_nifti_label(result_path)
    else:
        volume = load_labelmap(result_path)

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
                except Exception:
                    mri_slice_list = []
    except Exception:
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


@router.get("/demo-cases")
async def get_demo_cases():
    """获取可用的预计算演示病例列表"""
    demo_cases = inference_service.get_demo_cases()
    return {
        "count": len(demo_cases),
        "cases": demo_cases,
    }
