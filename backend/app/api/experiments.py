"""实验管理 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.schemas import (
    AblationResult,
    ExperimentWithMetric,
    RadarDataPoint,
    ScatterPoint,
)
from app.services import experiment_service

router = APIRouter(prefix="/api/experiments", tags=["experiments"])


@router.get("", response_model=list[ExperimentWithMetric])
def list_experiments(
    group: str | None = Query(None, description="按实验组筛选: baseline/width/ablation/comparison/final"),
    db: Session = Depends(get_db),
):
    """获取所有实验列表（含指标）"""
    return experiment_service.get_experiments(db, group)


# 注意: 具体路由必须在 /{exp_id} 之前定义
@router.get("/compare", response_model=list[ExperimentWithMetric])
def compare_experiments(
    ids: str = Query(..., description="逗号分隔的实验ID，如 E001,E002"),
    db: Session = Depends(get_db),
):
    """对比多个实验"""
    id_list = [i.strip() for i in ids.split(",") if i.strip()]
    return experiment_service.compare_experiments(db, id_list)


@router.get("/scatter", response_model=list[ScatterPoint])
def scatter_data(
    x: str = Query("params_m", description="X轴指标名"),
    y: str = Query("dice_avg", description="Y轴指标名"),
    db: Session = Depends(get_db),
):
    """散点图数据"""
    return experiment_service.get_scatter_data(db, x, y)


@router.get("/radar", response_model=list[RadarDataPoint])
def radar_data(
    ids: str | None = Query(None, description="逗号分隔的实验ID"),
    db: Session = Depends(get_db),
):
    """雷达图数据"""
    id_list = [i.strip() for i in ids.split(",") if i.strip()] if ids else None
    return experiment_service.get_radar_data(db, id_list)


@router.get("/ablation", response_model=list[AblationResult])
def ablation_data(db: Session = Depends(get_db)):
    """消融实验数据"""
    return experiment_service.get_ablation_data(db)


@router.get("/{exp_id}", response_model=ExperimentWithMetric)
def get_experiment_detail(exp_id: str, db: Session = Depends(get_db)):
    """获取单个实验详情"""
    result = experiment_service.get_experiment(db, exp_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"实验 {exp_id} 不存在")
    return result
