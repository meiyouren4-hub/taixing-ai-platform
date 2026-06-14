"""Additional tests for Product Service - sharing, analytics, upgrade."""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone


class TestProductSharing:
    def test_create_share_link_no_user(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import create_share_link
            result = create_share_link("nonexistent")
            assert "error" in result

    def test_create_share_link_no_universe(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session

            mock_user = MagicMock()
            mock_user.id = "user-123"
            mock_user.username = "testuser"
            mock_user.plan = "free"
            mock_session.query.return_value.filter.return_value.first.side_effect = [
                mock_user,  # user found
                None,       # no active universe
            ]

            from app.core.product_service import create_share_link
            result = create_share_link("testuser")
            assert "error" in result

    def test_resolve_share_link_not_found(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import resolve_share_link
            result = resolve_share_link("badcode")
            assert "error" in result


class TestProductAnalytics:
    def test_analytics_overview_structure(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.count.return_value = 5
            mock_session.query.return_value.filter.return_value.count.return_value = 5
            mock_session.query.return_value.filter.return_value.all.return_value = []
            mock_session.query.return_value.join.return_value.filter.return_value.group_by.return_value.order_by.return_value.limit.return_value.all.return_value = []

            from app.core.product_service import get_analytics_overview
            result = get_analytics_overview()
            assert result["total_users"] >= 0
            assert "active_today" in result

    def test_log_action_no_user(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import log_action
            log_action("nonexistent", "chat")
            mock_session.add.assert_not_called()


class TestProductUpgrade:
    def test_simulate_upgrade_no_user(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session
            mock_session.query.return_value.filter.return_value.first.return_value = None

            from app.core.product_service import simulate_upgrade
            result = simulate_upgrade("nonexistent", "pro")
            assert "error" in result

    def test_simulate_upgrade_invalid_plan(self):
        with patch("app.core.product_service.SessionLocal") as mock_db:
            mock_session = MagicMock()
            mock_db.return_value = mock_session

            mock_user = MagicMock()
            mock_user.plan = "free"
            mock_session.query.return_value.filter.return_value.first.return_value = mock_user

            from app.core.product_service import simulate_upgrade
            result = simulate_upgrade("testuser", "invalid_plan")
            assert "error" in result
