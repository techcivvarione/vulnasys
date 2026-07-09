from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.db.session import get_db
from app.auth.deps import get_current_user
from app.models.finding import Finding

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    # Severity counts
    severities = ["Critical", "High", "Medium", "Low"]
    severity_counts = {}

    for sev in severities:
        severity_counts[sev] = (
            db.query(Finding)
            .filter(Finding.severity == sev)
            .count()
        )

    # Recent findings
    recent_findings = (
        db.query(Finding)
        .order_by(Finding.created_at.desc())
        .limit(5)
        .all()
    )

    recent_findings_data = [
        {
            "id": f.id,
            "title": f.title,
            "severity": f.severity,
        }
        for f in recent_findings
    ]

    # Trend: last 7 days
    today = datetime.utcnow()
    trend = []

    for i in range(6, -1, -1):
        start = (today - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        end = start + timedelta(days=1)

        count = (
            db.query(Finding)
            .filter(Finding.created_at >= start)
            .filter(Finding.created_at < end)
            .count()
        )
        trend.append(count)

    return {
        "severity": severity_counts,
        "recent_findings": recent_findings_data,
        "trend": trend,
    }
