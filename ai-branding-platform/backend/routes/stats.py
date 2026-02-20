from datetime import datetime, timezone
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import GeneratedResult, User
from schemas import DashboardStats

router = APIRouter(tags=["stats"])

SERVICE_TYPES = ["brand_name", "logo", "content", "sentiment"]


def _build_counts(rows) -> Dict[str, int]:
    counts = {service: 0 for service in SERVICE_TYPES}
    for service_type, total in rows:
        counts[str(service_type)] = int(total)
    return counts


def _counts_by_type(db: Session, user_id: Optional[int], since: Optional[datetime]) -> Dict[str, int]:
    query = (
        db.query(GeneratedResult.type, func.count(GeneratedResult.id))
    )
    if user_id is not None:
        query = query.filter(GeneratedResult.user_id == user_id)
    if since is not None:
        query = query.filter(GeneratedResult.created_at >= since)
    rows = query.group_by(GeneratedResult.type).all()
    return _build_counts(rows)


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    scope: str = "global",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardStats:
    scope = scope.strip().lower()
    if scope not in {"global", "user"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="scope must be 'global' or 'user'",
        )

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    year_start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)

    user_id = None if scope == "global" else current_user.id

    month_counts = _counts_by_type(db, user_id, month_start)
    year_counts = _counts_by_type(db, user_id, year_start)

    month_total = sum(month_counts.values())
    year_total = sum(year_counts.values())

    most_used_type = None
    most_used_count = 0
    if year_total:
        most_used_type = max(year_counts, key=year_counts.get)
        most_used_count = int(year_counts.get(most_used_type, 0))

    return DashboardStats(
        scope=scope,
        month_total=month_total,
        year_total=year_total,
        month_by_type=month_counts,
        year_by_type=year_counts,
        most_used_type=most_used_type,
        most_used_count=most_used_count,
    )
