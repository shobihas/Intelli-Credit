"""Helper for recording entries in the Tech Support activity/audit log."""

from typing import Optional
from sqlalchemy.orm import Session

from app.models.models import ActivityLog, User


def log_activity(
    db: Session,
    actor: Optional[User],
    action: str,
    target_type: Optional[str] = None,
    target_id=None,
    target_label: Optional[str] = None,
    details: Optional[str] = None,
):
    entry = ActivityLog(
        actor_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else None,
        actor_role=actor.role.value if actor else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        target_label=target_label,
        details=details,
    )
    db.add(entry)
