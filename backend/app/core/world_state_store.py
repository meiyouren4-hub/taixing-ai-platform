"""WorldState persistence layer - PostgreSQL."""
import logging
from sqlalchemy import desc
from app.core.models import WorldStateSnapshot
from app.core.world_state import WorldState
from app.core.db import SessionLocal

logger = logging.getLogger(__name__)

def save_state(state):
    db = SessionLocal()
    try:
        snap = WorldStateSnapshot(version=state.version, data=state.to_dict(), parent_version=state.parent_version)
        db.add(snap); db.commit(); db.refresh(snap)
        return state
    except Exception as exc:
        db.rollback()
        logger.error("Failed to save WorldState v%s: %s", state.version, exc)
        raise
    finally:
        db.close()

def load_latest():
    db = SessionLocal()
    try:
        snap = db.query(WorldStateSnapshot).order_by(desc(WorldStateSnapshot.version)).first()
        return WorldState.from_dict(snap.data) if snap else WorldState()
    except Exception as exc:
        logger.error("Failed to load latest WorldState: %s", exc)
        raise
    finally:
        db.close()

def load_version(version):
    db = SessionLocal()
    try:
        snap = db.query(WorldStateSnapshot).filter(WorldStateSnapshot.version == version).first()
        return WorldState.from_dict(snap.data) if snap else None
    except Exception as exc:
        logger.error("Failed to load WorldState v%s: %s", version, exc)
        raise
    finally:
        db.close()

def list_versions():
    db = SessionLocal()
    try:
        snaps = db.query(WorldStateSnapshot).order_by(desc(WorldStateSnapshot.version)).all()
        return [{"version": s.version, "parent_version": s.parent_version, "created_at": s.created_at.isoformat() if s.created_at else None} for s in snaps]
    except Exception as exc:
        logger.error("Failed to list WorldState versions: %s", exc)
        raise
    finally:
        db.close()

def delete_all():
    db = SessionLocal()
    try:
        db.query(WorldStateSnapshot).delete(); db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Failed to delete all WorldState snapshots: %s", exc)
        raise
    finally:
        db.close()
