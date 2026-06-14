"""Audit logging service."""
import logging
from typing import Optional
from app.core.db import SessionLocal
from app.core.models import AuditLog

logger = logging.getLogger(__name__)


def log_action(
    action: str, user: str = "anonymous",
    resource: str = "", resource_id: str = "",
    detail: str = "", ip_address: str = "",
    success: bool = True, db: Optional = None,
):
    """Record an auditable action. Fails gracefully if DB unavailable."""
    if db is None:
        db = SessionLocal()
        own_db = True
    else:
        own_db = False
    try:
        entry = AuditLog(
            user=user, action=action, resource=resource,
            resource_id=resource_id, detail=detail[:500],
            ip_address=ip_address, success=success,
        )
        db.add(entry)
        if own_db:
            db.commit()
    except Exception as exc:
        logger.warning("Audit log failed (non-critical): %s", exc)
        if own_db:
            db.rollback()
    finally:
        if own_db:
            db.close()


def get_audit_logs(
    limit: int = 100, offset: int = 0,
    user: Optional[str] = None, action: Optional[str] = None,
    resource: Optional[str] = None, db: Optional = None,
) -> list:
    close_db = db is None
    if close_db:
        db = SessionLocal()
    try:
        q = db.query(AuditLog)
        if user: q = q.filter(AuditLog.user == user)
        if action: q = q.filter(AuditLog.action == action)
        if resource: q = q.filter(AuditLog.resource == resource)
        return q.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    finally:
        if close_db:
            db.close()
