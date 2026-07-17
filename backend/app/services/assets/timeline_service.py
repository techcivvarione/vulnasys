"""Timeline/Activity tab. Both are the same audit_log-derived feed (see
app/api/schemas/assets/timeline.py docstring) -- one query, reused for
both tab labels, rather than a duplicate table/endpoint."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.assets import access


def list_timeline(db: Session, asset_id: int, user: User, *, limit: int = 50, offset: int = 0):
    asset = access.require_asset_or_404(db, asset_id)
    access.require_asset_access(db, asset, user)

    query = db.query(AuditLog).filter(
        AuditLog.resource_type == "asset", AuditLog.resource_id == asset_id
    )
    total = query.count()
    events = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()

    actor_ids = {e.actor_user_id for e in events if e.actor_user_id}
    actors = (
        {u.id: u.username for u in db.query(User).filter(User.id.in_(actor_ids)).all()}
        if actor_ids
        else {}
    )
    return events, actors, total


def recent_activity(db: Session, asset_id: int, limit: int = 5) -> list[dict]:
    """Used by the Overview tab -- no access check here, caller
    (overview_service.get_overview) already performed it."""
    events = (
        db.query(AuditLog)
        .filter(AuditLog.resource_type == "asset", AuditLog.resource_id == asset_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    actor_ids = {e.actor_user_id for e in events if e.actor_user_id}
    actors = (
        {u.id: u.username for u in db.query(User).filter(User.id.in_(actor_ids)).all()}
        if actor_ids
        else {}
    )
    return [
        {
            "action": e.action,
            "actor_username": actors.get(e.actor_user_id),
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]
