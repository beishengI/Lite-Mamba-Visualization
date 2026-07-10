"""导出 API"""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.export_service import export_csv, export_latex

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/csv", response_class=PlainTextResponse)
def export_experiments_csv(
    experiment_ids: str = Query(..., description="逗号分隔的实验ID"),
    db: Session = Depends(get_db),
):
    """导出实验数据为 CSV"""
    ids = [i.strip() for i in experiment_ids.split(",") if i.strip()]
    csv_content = export_csv(db, ids)
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=experiments.csv"},
    )


@router.get("/latex", response_class=PlainTextResponse)
def export_experiments_latex(
    experiment_ids: str = Query(..., description="逗号分隔的实验ID"),
    db: Session = Depends(get_db),
):
    """导出实验数据为 LaTeX 表格"""
    ids = [i.strip() for i in experiment_ids.split(",") if i.strip()]
    latex_content = export_latex(db, ids)
    return PlainTextResponse(
        content=latex_content,
        media_type="text/plain",
        headers={"Content-Disposition": "attachment; filename=experiments.tex"},
    )
