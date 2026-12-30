"""
Report generation API: PDF, HTML, JSON reports for experiments.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Experiment, User
from app.core.security import get_current_active_user
from app.api.v1.schemas import ReportGenerateRequest
from app.services.reports.generator import ReportGenerator

router = APIRouter()


@router.post("/generate")
async def generate_report(
    request: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Generate a comprehensive experiment report."""
    experiment = db.query(Experiment).filter(
        Experiment.id == request.experiment_id,
        Experiment.user_id == current_user.id
    ).first()

    if not experiment:
        raise HTTPException(status_code=404, detail="Experiment not found")

    if experiment.status.value != "completed":
        raise HTTPException(status_code=400, detail="Experiment not completed yet")

    generator = ReportGenerator()
    report_path = generator.generate(experiment, format=request.format)

    if not os.path.exists(report_path):
        raise HTTPException(status_code=500, detail="Report generation failed")

    media_type = {
        "pdf": "application/pdf",
        "html": "text/html",
        "json": "application/json"
    }.get(request.format, "application/octet-stream")

    return FileResponse(
        report_path,
        media_type=media_type,
        filename=f"report_{experiment.uuid}.{request.format}"
    )
