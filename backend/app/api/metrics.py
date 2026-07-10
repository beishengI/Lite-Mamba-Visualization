"""指标 API"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.schemas import DistributionData, PerCaseMetric
from app.services import metrics_service

router = APIRouter(prefix="/api/experiments", tags=["metrics"])


@router.get("/{exp_id}/distribution", response_model=list[DistributionData])
def get_distribution(exp_id: str, db: Session = Depends(get_db)):
    """获取单实验的 per-case 指标分布"""
    return metrics_service.get_distribution(db, exp_id)


@router.get("/{exp_id}/per-case", response_model=list[PerCaseMetric])
def get_per_case(exp_id: str, db: Session = Depends(get_db)):
    """获取单实验的 per-case 明细数据"""
    return metrics_service.get_per_case_metrics(db, exp_id)
