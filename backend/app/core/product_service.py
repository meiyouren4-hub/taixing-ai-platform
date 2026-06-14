"""
Product Experience Loop Service.

Handles:
  - User onboarding (create account + universe)
  - Starter world presets
  - Share link generation
  - Analytics logging + queries
  - Usage quotas + plan limits
"""
import uuid
import secrets
import string
from datetime import datetime, timezone, timedelta
import logging
from typing import Optional

logger = logging.getLogger(__name__)

from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.core.db import SessionLocal
from app.core.models import (
    UserAccount, Universe, ShareLink, AnalyticsEvent, UsageQuota,
    PLAN_LIMITS, STARTER_WORLDS,
)
from app.core.world_state import WorldState
from app.core.world_state_store import save_state
from app.core.world_sync import sync_to_neo4j
from app.core.world_engine import get_state, set_state


# ============================================================
# Onboarding
# ============================================================

def create_user(username: str, display_name: str = "", plan: str = "free") -> UserAccount:
    """Create a new user account."""
    db = SessionLocal()
    try:
        existing = db.query(UserAccount).filter(UserAccount.username == username).first()
        if existing:
            return existing
        user = UserAccount(username=username, display_name=display_name or username, plan=plan)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


def get_user(user_id: str) -> Optional[UserAccount]:
    db = SessionLocal()
    try:
        uid = uuid.UUID(user_id) if isinstance(user_id, str) else user_id
        return db.query(UserAccount).filter(UserAccount.id == uid).first()
    finally:
        db.close()


def get_user_by_username(username: str) -> Optional[UserAccount]:
    db = SessionLocal()
    try:
        return db.query(UserAccount).filter(UserAccount.username == username).first()
    finally:
        db.close()


def setup_universe(
    username: str,
    universe_title: str = "",
    starter_world: str = "medieval_fantasy",
) -> dict:
    """
    Full onboarding: create user (if needed) + create universe + load starter world
    into WorldState + persist to Neo4j.
    """
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            user = create_user(username)

        # Check if user already has an active universe
        existing = db.query(Universe).filter(
            Universe.user_id == user.id, Universe.is_active == True
        ).first()
        if existing:
            return {"status": "already_exists", "universe": _universe_to_dict(existing), "user": _user_to_dict(user)}

        # Get starter world preset
        preset = STARTER_WORLDS.get(starter_world)
        if not preset:
            starter_world = "medieval_fantasy"
            preset = STARTER_WORLDS[starter_world]

        # Create universe record
        universe = Universe(
            user_id=user.id,
            title=universe_title or preset["title"],
            description=preset.get("description", ""),
            starter_world_key=starter_world,
        )
        db.add(universe)
        db.flush()

        # Build WorldState from preset
        state = WorldState(version=1)
        state.created_at = datetime.now(timezone.utc).isoformat()

        for c in preset.get("characters", []):
            state.add_character(**c)
        for f in preset.get("factions", []):
            state.add_faction(**f)
        for e in preset.get("events", []):
            state.add_event(**e)
        for r in preset.get("relationships", []):
            state.add_relation(**r)

        state.version = 1
        save_state(state)
        sync_to_neo4j(state)
        set_state(state)

        universe.world_state_version = state.version
        user.onboarding_completed = True
        user.last_active_at = datetime.now(timezone.utc)

        # Log analytics
        db.add(AnalyticsEvent(
            user_id=user.id, universe_id=universe.id,
            action="onboarding_complete",
            detail={"starter_world": starter_world, "characters": len(preset.get("characters", [])), "factions": len(preset.get("factions", []))},
        ))

        db.commit()

        return {
            "status": "created",
            "universe": _universe_to_dict(universe),
            "user": _user_to_dict(user),
            "world_state": {
                "characters": len(state.characters),
                "factions": len(state.factions),
                "events": len(state.events),
                "relationships": len(state.relationships),
                "version": state.version,
            },
        }
    except Exception as exc:
        db.rollback()
        logger.error("Failed to setup universe for %s: %s", username, exc)
        raise
    finally:
        db.close()


def _user_to_dict(u: UserAccount) -> dict:
    return {
        "id": str(u.id),
        "username": u.username,
        "display_name": u.display_name,
        "plan": u.plan,
        "onboarding_completed": u.onboarding_completed,
        "created_at": u.created_at.isoformat(),
    }


def _universe_to_dict(u: Universe) -> dict:
    return {
        "id": str(u.id),
        "title": u.title,
        "description": u.description,
        "starter_world_key": u.starter_world_key,
        "world_state_version": u.world_state_version,
        "created_at": u.created_at.isoformat(),
    }


# ============================================================
# Sharing
# ============================================================

def _generate_share_code(length: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def create_share_link(username: str, expires_in_hours: int = 0) -> dict:
    """Generate a shareable link for the user's universe."""
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            return {"error": "User not found"}

        universe = db.query(Universe).filter(
            Universe.user_id == user.id, Universe.is_active == True
        ).first()
        if not universe:
            return {"error": "No active universe found. Please complete onboarding first."}

        # Check daily share quota
        usage = _get_or_create_usage(user.id, db)
        plan_limits = PLAN_LIMITS.get(user.plan, PLAN_LIMITS["free"])
        daily_limit = plan_limits["shares_per_day"]
        if daily_limit != -1 and usage.share_count >= daily_limit:
            return {"error": f"Daily share limit reached ({daily_limit}). Upgrade to Pro for more."}

        code = _generate_share_code()
        link = ShareLink(
            universe_id=universe.id,
            code=code,
            created_by=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=expires_in_hours) if expires_in_hours > 0 else None,
        )
        db.add(link)

        usage.share_count += 1

        # Log analytics
        db.add(AnalyticsEvent(
            user_id=user.id, universe_id=universe.id,
            action="share_created",
            detail={"code": code},
        ))

        db.commit()
        return {"code": code, "url": f"/shared/{code}", "expires_at": link.expires_at.isoformat() if link.expires_at else None}
    except Exception as exc:
        db.rollback()
        logger.error("Failed to create share link for %s: %s", username, exc)
        raise
    finally:
        db.close()


def resolve_share_link(code: str) -> dict:
    """Resolve a share code to universe data."""
    db = SessionLocal()
    try:
        link = db.query(ShareLink).filter(
            ShareLink.code == code, ShareLink.is_active == True
        ).first()
        if not link:
            return {"error": "Share link not found or expired"}

        if link.expires_at and link.expires_at < datetime.now(timezone.utc):
            link.is_active = False
            db.commit()
            return {"error": "Share link has expired"}

        # Increment view count
        link.views += 1

        # Get current world state
        state = get_state()

        db.commit()

        return {
            "universe": _universe_to_dict(link.universe),
            "world_state": {
                "characters": len(state.characters),
                "factions": len(state.factions),
                "events": len(state.events),
                "relationships": len(state.relationships),
                "version": state.version,
            },
            "views": link.views,
        }
    except Exception as exc:
        db.rollback()
        logger.error("Failed to resolve share link %s: %s", code, exc)
        raise
    finally:
        db.close()


# ============================================================
# Analytics
# ============================================================

def log_action(
    username: str,
    action: str,
    detail: Optional[dict] = None,
) -> None:
    """Log a user action for analytics."""
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            return

        universe = db.query(Universe).filter(
            Universe.user_id == user.id, Universe.is_active == True
        ).first()

        event = AnalyticsEvent(
            user_id=user.id,
            universe_id=universe.id if universe else None,
            action=action,
            detail=detail or {},
        )
        db.add(event)

        user.last_active_at = datetime.now(timezone.utc)

        # Update usage quota
        usage = _get_or_create_usage(user.id, db)
        if action == "chat":
            usage.chat_count += 1
        elif action == "world_tick":
            usage.tick_count += 1
        elif action == "api_call":
            usage.api_calls += 1

        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to log action %s for %s: %s", action, username, exc)
    finally:
        db.close()


def get_analytics_overview() -> dict:
    """Get platform analytics overview."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)

        total_users = db.query(UserAccount).count()
        active_today = db.query(UserAccount).filter(UserAccount.last_active_at >= today_start).count()
        active_week = db.query(UserAccount).filter(UserAccount.last_active_at >= week_start).count()
        total_universes = db.query(Universe).filter(Universe.is_active == True).count()

        # Action counts
        actions_today = db.query(AnalyticsEvent).filter(AnalyticsEvent.created_at >= today_start).count()
        actions_week = db.query(AnalyticsEvent).filter(AnalyticsEvent.created_at >= week_start).count()

        # Action breakdown
        action_breakdown = {}
        for row in db.query(AnalyticsEvent.action, func.count(AnalyticsEvent.id)).filter(
            AnalyticsEvent.created_at >= week_start
        ).group_by(AnalyticsEvent.action).all():
            action_breakdown[row[0]] = row[1]

        # Most active users
        top_users = []
        for row in db.query(
            UserAccount.username, func.count(AnalyticsEvent.id).label("cnt")
        ).join(
            AnalyticsEvent, AnalyticsEvent.user_id == UserAccount.id
        ).filter(
            AnalyticsEvent.created_at >= week_start
        ).group_by(UserAccount.username).order_by(desc("cnt")).limit(5).all():
            top_users.append({"username": row[0], "actions": row[1]})

        return {
            "total_users": total_users,
            "active_today": active_today,
            "active_this_week": active_week,
            "total_universes": total_universes,
            "actions_today": actions_today,
            "actions_this_week": actions_week,
            "action_breakdown": action_breakdown,
            "top_users": top_users,
            "timestamp": now.isoformat(),
        }
    finally:
        db.close()


def get_world_activity(universe_id: Optional[str] = None) -> list[dict]:
    """Get recent activity events."""
    db = SessionLocal()
    try:
        q = db.query(AnalyticsEvent).filter(AnalyticsEvent.created_at >= datetime.now(timezone.utc) - timedelta(days=1))
        if universe_id:
            q = q.filter(AnalyticsEvent.universe_id == uuid.UUID(universe_id))
        events = q.order_by(desc(AnalyticsEvent.created_at)).limit(50).all()
        return [
            {
                "id": str(e.id),
                "action": e.action,
                "detail": e.detail,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ]
    finally:
        db.close()


# ============================================================
# Usage & Quotas
# ============================================================

def _get_or_create_usage(user_id, db) -> UsageQuota:
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)

    usage = db.query(UsageQuota).filter(
        UsageQuota.user_id == user_id,
        UsageQuota.period_start >= today_start,
    ).first()

    if not usage:
        usage = UsageQuota(
            user_id=user_id,
            period_start=today_start,
            period_end=tomorrow_start,
        )
        db.add(usage)
        db.flush()

    return usage


def check_usage(username: str, action: str) -> dict:
    """Check if user can perform an action based on plan limits."""
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            return {"allowed": False, "reason": "User not found"}

        limits = PLAN_LIMITS.get(user.plan, PLAN_LIMITS["free"])
        usage = _get_or_create_usage(user.id, db)

        limit_map = {
            "chat": ("chats_per_day", usage.chat_count),
            "world_tick": ("ticks_per_day", usage.tick_count),
            "share": ("shares_per_day", usage.share_count),
        }

        if action in limit_map:
            limit_key, current = limit_map[action]
            limit = limits[limit_key]
            if limit != -1 and current >= limit:
                return {
                    "allowed": False,
                    "reason": f"Daily {action} limit reached ({limit}). Upgrade to Pro for unlimited.",
                    "limit": limit,
                    "used": current,
                    "plan": user.plan,
                }

        return {
            "allowed": True,
            "plan": user.plan,
            "limits": limits,
        }
    finally:
        db.close()


def get_usage_status(username: str) -> dict:
    """Get full usage status for a user."""
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            return {"error": "User not found"}

        limits = PLAN_LIMITS.get(user.plan, PLAN_LIMITS["free"])
        usage = _get_or_create_usage(user.id, db)

        state = get_state()

        return {
            "plan": user.plan,
            "limits": limits,
            "daily_usage": {
                "chats": {"used": usage.chat_count, "limit": limits["chats_per_day"]},
                "ticks": {"used": usage.tick_count, "limit": limits["ticks_per_day"]},
                "shares": {"used": usage.share_count, "limit": limits["shares_per_day"]},
            },
            "world_size": {
                "characters": len(state.characters),
                "factions": len(state.factions),
                "events": len(state.events),
                "relationships": len(state.relationships),
                "character_limit": limits["max_characters"],
            },
            "upgrade_url": "/upgrade",
        }
    finally:
        db.close()


# ============================================================
# Plan Upgrade
# ============================================================

def get_available_plans() -> dict:
    """Get available plan info for upgrade UI."""
    return {
        "plans": {
            "free": {
                "name": "Free",
                "price": "$0/mo",
                "features": [
                    "10 characters max",
                    "50 chats/day",
                    "20 world ticks/day",
                    "Basic analytics",
                ],
                "recommended": False,
            },
            "pro": {
                "name": "Pro",
                "price": "$9.99/mo",
                "features": [
                    "100 characters max",
                    "500 chats/day",
                    "200 world ticks/day",
                    "Export universe data",
                    "Priority support",
                ],
                "recommended": True,
            },
            "enterprise": {
                "name": "Enterprise",
                "price": "Custom",
                "features": [
                    "Unlimited everything",
                    "Custom starter worlds",
                    "Dedicated infrastructure",
                    "White-label option",
                    "API access",
                ],
                "recommended": False,
            },
        },
        "upgrade_endpoint": "/upgrade",
    }


def simulate_upgrade(username: str, target_plan: str) -> dict:
    """Simulate a plan upgrade (placeholder for payment integration)."""
    db = SessionLocal()
    try:
        user = get_user_by_username(username)
        if not user:
            return {"error": "User not found"}

        if target_plan not in PLAN_LIMITS:
            return {"error": f"Invalid plan: {target_plan}"}

        old_plan = user.plan
        user.plan = target_plan

        db.add(AnalyticsEvent(
            user_id=user.id,
            action="plan_upgrade",
            detail={"from": old_plan, "to": target_plan},
        ))
        db.commit()

        return {
            "status": "upgraded",
            "from": old_plan,
            "to": target_plan,
            "message": f"Upgraded from {old_plan} to {target_plan}."
        }
    except Exception as exc:
        db.rollback()
        logger.error("Failed to upgrade plan for %s: %s", username, exc)
        raise
    finally:
        db.close()
