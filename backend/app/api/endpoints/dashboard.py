"""Dashboard analytics endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.database import get_db
from app.models.application import Application
from app.models.verification_report import VerificationReport
from app.models.document import Document
from app.models.user import User
from app.core.security import get_current_user

router = APIRouter()


@router.get("/stats")
def get_stats(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Return aggregate statistics for the dashboard."""
    base_q = db.query(Application)
    if current_user.role != "admin":
        base_q = base_q.filter(Application.user_id == current_user.id)

    total     = base_q.count()
    approved  = base_q.filter(Application.status == "approved").count()
    rejected  = base_q.filter(Application.status == "rejected").count()
    pending   = base_q.filter(Application.status == "pending").count()
    manual    = base_q.filter(Application.status == "manual_review").count()

    # Fraud alerts
    fraud_q = db.query(VerificationReport).filter(VerificationReport.fraud_flag == True)
    fraud_count = fraud_q.count()

    # Average verification score
    avg_score = db.query(func.avg(VerificationReport.verification_score)).scalar() or 0

    # Monthly applications (last 6 months)
    monthly = db.query(
        func.date_trunc("month", Application.created_at).label("month"),
        func.count(Application.id).label("count"),
    ).group_by("month").order_by("month").limit(6).all()

    return {
        "total_applications": total,
        "approved": approved,
        "rejected": rejected,
        "pending": pending,
        "manual_review": manual,
        "fraud_alerts": fraud_count,
        "avg_verification_score": round(float(avg_score), 1),
        "monthly_trend": [
            {"month": str(m.month)[:7], "count": m.count} for m in monthly
        ],
    }
