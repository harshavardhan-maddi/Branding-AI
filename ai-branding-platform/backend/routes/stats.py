from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user_optional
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


def _counts_by_type(db: Session, user_id: Optional[int]) -> Dict[str, int]:
    query = db.query(GeneratedResult.type, func.count(GeneratedResult.id))
    if user_id is not None:
        query = query.filter(GeneratedResult.user_id == user_id)
    rows = query.group_by(GeneratedResult.type).all()
    return _build_counts(rows)


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    scope: str = "global",
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> DashboardStats:
    scope = scope.strip().lower()
    if scope not in {"global", "user"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="scope must be 'global' or 'user'",
        )

    if scope == "user" and current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for user scope",
        )

    user_id = None if scope == "global" else current_user.id

    total_counts = _counts_by_type(db, user_id)
    total = sum(total_counts.values())

    most_used_type = None
    most_used_count = 0
    if total:
        most_used_type = max(total_counts, key=total_counts.get)
        most_used_count = int(total_counts.get(most_used_type, 0))

    return DashboardStats(
        scope=scope,
        total=total,
        by_type=total_counts,
        most_used_type=most_used_type,
        most_used_count=most_used_count,
    )
