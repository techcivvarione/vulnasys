from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    *,
    actor_user_id: int | None,
    action: str,
    resource_type: str | None = None,
    resource_id: int | None = None,
    metadata: dict | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """
    Write a single audit log row. Intentionally does its own commit so that
    an audit-write failure can never silently roll back the caller's actual
    business transaction (which has already been committed by the time this
    is called in every current call site).
    """
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        event_metadata=metadata,
        ip_address=ip_address,
    )
    db.add(entry)
    db.commit()
    return entry
