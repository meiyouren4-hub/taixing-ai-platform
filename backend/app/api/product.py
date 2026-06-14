"""
Product Experience Loop API.

Endpoints:
  POST /onboarding/setup        -- create user + universe with starter world
  GET  /onboarding/starter-worlds -- list available starter worlds
  POST /universe/share           -- generate share link
  GET  /universe/shared/{code}   -- view shared universe
  GET  /analytics/overview       -- platform analytics
  GET  /analytics/activity       -- recent activity feed
  GET  /usage/status             -- current usage + quota info
  POST /engagement/action        -- track user action
  GET  /plans                    -- list available plans
  POST /plans/upgrade            -- simulate plan upgrade
"""
from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.product_service import (
    setup_universe,
    create_share_link,
    resolve_share_link,
    get_analytics_overview,
    get_world_activity,
    get_usage_status,
    check_usage,
    log_action,
    get_available_plans,
    simulate_upgrade,
)
from app.core.models import STARTER_WORLDS
from app.schemas.models import (
    OnboardingRequest,
    ShareRequest,
    UpgradeRequest,
    EngagementRequest,
    UsageCheckRequest,
)

router = APIRouter(tags=["product"])


# -- Onboarding --


@router.post("/onboarding/setup")
def onboarding_setup(body: OnboardingRequest):
    """Create user account + universe with a starter world preset."""
    return setup_universe(body.username, body.universe_title, body.starter_world)


@router.get("/onboarding/starter-worlds")
def list_starter_worlds():
    """List available starter world presets."""
    return {
        key: {
            "title": w["title"], "description": w["description"],
            "characters": len(w["characters"]), "factions": len(w["factions"]),
        }
        for key, w in STARTER_WORLDS.items()
    }


# -- Sharing --


@router.post("/universe/share")
def share_universe(body: ShareRequest):
    """Generate a shareable universe link."""
    return create_share_link(body.username, body.expires_in_hours)


@router.get("/universe/shared/{code}")
def view_shared_universe(code: str):
    """View a shared universe."""
    return resolve_share_link(code)


# -- Analytics --


@router.get("/analytics/overview")
def analytics_overview():
    """Get platform analytics overview."""
    return get_analytics_overview()


@router.get("/analytics/activity")
def activity_feed(universe_id: str = Query("", description="Optional universe ID filter")):
    """Get recent activity events."""
    return get_world_activity(universe_id if universe_id else None)


# -- Usage & Quotas --


@router.get("/usage/status")
def usage_status(username: str = Query(..., min_length=2, max_length=100, description="Username")):
    """Get current usage status and quota info."""
    return get_usage_status(username)


@router.get("/usage/check")
def usage_check(body: UsageCheckRequest = Depends()):
    """Check if user can perform a given action."""
    return check_usage(body.username, body.action)


# -- Engagement --


@router.post("/engagement/action")
def track_action(body: EngagementRequest):
    """Track a user engagement action."""
    log_action(body.username, body.action)
    return {"status": "logged", "username": body.username, "action": body.action}


# -- Plans & Upgrade --


@router.get("/plans")
def list_plans():
    """Get available plans with features and pricing."""
    return get_available_plans()


@router.post("/plans/upgrade")
def upgrade_plan(body: UpgradeRequest):
    """Upgrade user plan (placeholder - no payment processing)."""
    return simulate_upgrade(body.username, body.target_plan)
