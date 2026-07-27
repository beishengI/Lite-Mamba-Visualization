"""导出 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.export_service import export_csv, export_latex, export_markdown, export_pdf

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


@router.get("/markdown", response_class=PlainTextResponse)
def export_experiments_markdown(
    experiment_ids: str = Query(..., description="逗号分隔的实验ID"),
    db: Session = Depends(get_db),
):
    """导出完整 Markdown 报告"""
    ids = [i.strip() for i in experiment_ids.split(",") if i.strip()]
    md_content = export_markdown(db, ids)
    return PlainTextResponse(
        content=md_content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=experiment-report.md"},
    )


@router.get("/pdf")
def export_experiments_pdf(
    experiment_ids: str = Query(..., description="逗号分隔的实验ID"),
    db: Session = Depends(get_db),
):
    """导出 PDF 报告（优先 WeasyPrint，回退 ReportLab）"""
    ids = [i.strip() for i in experiment_ids.split(",") if i.strip()]
    try:
        pdf_bytes = export_pdf(db, ids)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=experiment-report.pdf"},
    )
