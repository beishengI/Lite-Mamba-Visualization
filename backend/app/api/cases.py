"""病例数据 API"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.case import Case, Prediction
from app.schemas.schemas import CaseRead, PaginatedCaseResponse, SliceResponse
from app.services.mesh_service import build_mesh_payload
from app.services.nifti_service import get_labelmap_path, load_and_slice
from app.services.thumbnail_service import build_thumbnail
from app.utils.nifti_reader import find_mri_for_case

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("", response_model=PaginatedCaseResponse)
def list_cases(
    split: str = Query("test", description="数据集划分: train/val/test"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    """获取病例列表"""
    query = db.query(Case).filter(Case.split == split)
    total = query.count()
    cases = query.offset((page - 1) * page_size).limit(page_size).all()

    return PaginatedCaseResponse(
        items=[CaseRead.model_validate(c) for c in cases],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{case_id}/slice", response_model=SliceResponse)
def get_slice(
    case_id: str,
    exp_id: str = Query(..., description="实验ID"),
    plane: str = Query("axial", description="切面: axial/sagittal/coronal"),
    index: int = Query(64, ge=0, description="切片索引"),
    modality: str = Query("t1c", description="MRI 模态: t1n/t1c/t2f/t2w"),
    db: Session = Depends(get_db),
):
    """获取病例的指定切片数据"""
    # 查找病例
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 不存在")

    # 查找实验
    from app.models.experiment import Experiment

    exp = db.query(Experiment).filter(Experiment.exp_id == exp_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail=f"实验 {exp_id} 不存在")

    prediction = (
        db.query(Prediction)
        .filter(Prediction.experiment_id == exp.id)
        .filter(Prediction.case_id == case.id)
        .first()
    )

    if not prediction or not prediction.labelmap_path:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 在实验 {exp_id} 中无预测数据")

    try:
        data = load_and_slice(prediction.labelmap_path, plane, index, case_id=case_id, modality=modality)
    except Exception:
        raise HTTPException(status_code=404, detail=f"标签图文件加载失败")

    return SliceResponse(
        case_id=case_id,
        exp_id=exp_id,
        plane=plane,
        index=index,
        total_slices=data.get("total_slices", 128),
        prediction=data["prediction"],
        ground_truth=data.get("ground_truth", []),
        mri=data.get("mri", []),
    )


@router.get("/{case_id}/thumbnail")
def get_case_thumbnail(
    case_id: str,
    request: Request,
    modality: str = Query("t1c", description="MRI 模态: t1n/t1c/t2f/t2w"),
    size: int = Query(96, ge=32, le=256, description="缩略图边长（像素）"),
    db: Session = Depends(get_db),
):
    """病例缩略图（MRI 肿瘤最大轴位层，PNG）

    带磁盘缓存与 ETag；命中缓存时只读 PNG，不加载 NIfTI。
    """
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 不存在")

    result = build_thumbnail(case.case_id, modality=modality, size=size)
    if result is None:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 暂无 {modality} MRI 数据")

    png, digest = result
    etag = f'"{digest}"'
    headers = {"Cache-Control": "public, max-age=86400", "ETag": etag}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return Response(content=png, media_type="image/png", headers=headers)


@router.get("/{case_id}/mesh")
def get_case_mesh(
    case_id: str,
    exp_id: str = Query(..., description="实验ID"),
    downsample: int = Query(2, ge=1, le=4, description="网格降采样倍数，1 为全分辨率"),
    db: Session = Depends(get_db),
):
    """获取病例预测标签的 3D 表面网格（自定义 LMESH 二进制载荷）"""
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 不存在")

    from app.models.experiment import Experiment

    exp = db.query(Experiment).filter(Experiment.exp_id == exp_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail=f"实验 {exp_id} 不存在")

    prediction = (
        db.query(Prediction)
        .filter(Prediction.experiment_id == exp.id)
        .filter(Prediction.case_id == case.id)
        .first()
    )
    if not prediction or not prediction.labelmap_path:
        raise HTTPException(status_code=404, detail=f"病例 {case_id} 在实验 {exp_id} 中无预测数据")

    volume_path = get_labelmap_path(prediction.labelmap_path)
    if not volume_path.exists():
        raise HTTPException(status_code=404, detail=f"标签图文件不存在: {prediction.labelmap_path}")

    try:
        # 传入 T1c MRI 路径，网格载荷中额外携带脑组织外壳结构（找不到则降级）
        payload = build_mesh_payload(
            volume_path,
            downsample=downsample,
            mri_path=find_mri_for_case(case_id, "t1c"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"网格生成失败: {e}")

    return Response(
        content=payload,
        media_type="application/octet-stream",
        headers={"X-Mesh-Case": case_id, "Content-Disposition": f'inline; filename="{case_id}.lmesh"'},
    )
