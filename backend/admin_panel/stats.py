from datetime import date, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.models.user import User
from backend.models.qa_log import QALog
from backend.models.compliance_log import ComplianceLog


def get_dashboard_stats(db: Session) -> dict:
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()
    total_qa = db.query(QALog).count()
    total_blocked = db.query(ComplianceLog).count()

    total_attempts = total_qa + total_blocked
    block_rate = (total_blocked / total_attempts * 100) if total_attempts else 0.0

    avg_response_ms = db.query(func.avg(QALog.response_time_ms)).filter(
        QALog.response_time_ms.isnot(None)
    ).scalar() or 0.0

    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_qa": total_qa,
        "total_blocked": total_blocked,
        "block_rate": round(block_rate, 1),
        "avg_response_seconds": round(avg_response_ms / 1000, 2),
    }


def get_daily_trend(db: Session, days: int = 14) -> dict:
    start_date = date.today() - timedelta(days=days - 1)

    qa_rows = (
        db.query(func.date(QALog.created_at).label("d"), func.count().label("c"))
        .filter(func.date(QALog.created_at) >= start_date.isoformat())
        .group_by("d")
        .all()
    )
    blocked_rows = (
        db.query(func.date(ComplianceLog.created_at).label("d"), func.count().label("c"))
        .filter(func.date(ComplianceLog.created_at) >= start_date.isoformat())
        .group_by("d")
        .all()
    )
    qa_by_day = {row.d: row.c for row in qa_rows}
    blocked_by_day = {row.d: row.c for row in blocked_rows}

    labels, qa_counts, blocked_counts = [], [], []
    for i in range(days):
        d = (start_date + timedelta(days=i)).isoformat()
        labels.append(d[5:])  # MM-DD
        qa_counts.append(qa_by_day.get(d, 0))
        blocked_counts.append(blocked_by_day.get(d, 0))

    return {"labels": labels, "qa_counts": qa_counts, "blocked_counts": blocked_counts}
