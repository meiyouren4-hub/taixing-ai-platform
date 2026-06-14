"""Tests for Product Service."""
import pytest
from unittest.mock import patch, MagicMock


class TestProductService:
    def test_create_user(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import create_user
            user = create_user("testuser", "Test User")
            mock_session.add.assert_called()
            mock_session.commit.assert_called()
            mock_session.close.assert_called_once()

    def test_get_user_not_found(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import get_user_by_username
            user = get_user_by_username("nonexistent")
            assert user is None

    def test_get_available_plans_structure(self):
        from app.core.product_service import get_available_plans
        plans = get_available_plans()
        assert "plans" in plans
        assert "free" in plans["plans"]

    def test_setup_universe_with_valid_starter(self):
        """Full onboarding with all DB operations mocked."""
        with patch("app.core.product_service.SessionLocal") as mock_db,              patch("app.core.product_service.save_state"),              patch("app.core.product_service.sync_to_neo4j"),              patch("app.core.product_service.set_state"):

            mock_session = MagicMock()
            mock_db.return_value = mock_session

            # Mock all query().filter().first() calls to return None (new user, no existing universe, etc.)
            # Need enough None values for all calls: get_user_by_username, existing universe check,
            # plus any internal lookup calls
            mock_session.query.return_value.filter.return_value.first.return_value = None

            # Make add() set up proper mock attributes
            from datetime import datetime, timezone
            def _add_side_effect(obj):
                if hasattr(obj, 'id') and not obj.id:
                    obj.id = "test-uuid-456"
                if hasattr(obj, 'created_at') and not obj.created_at:
                    obj.created_at = datetime.now(timezone.utc)
                return None
            mock_session.add.side_effect = _add_side_effect
            mock_session.flush.return_value = None

            from app.core.product_service import setup_universe
            result = setup_universe("newuser", "My World", "medieval_fantasy")
            assert result["status"] == "created"
            assert "world_state" in result
            assert result["world_state"]["characters"] > 0

    def test_starter_worlds_available(self):
        from app.core.models import STARTER_WORLDS
        assert "medieval_fantasy" in STARTER_WORLDS

    def test_plan_limits_defined(self):
        from app.core.models import PLAN_LIMITS
        assert "free" in PLAN_LIMITS
        assert PLAN_LIMITS["free"]["chats_per_day"] == 50
