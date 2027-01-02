from unittest.mock import MagicMock, patch

import pytest

from packages.db import connection


@pytest.fixture(autouse=True)
def reset_pool():
    connection.close_pool()
    yield
    connection.close_pool()


@patch("packages.db.connection.ConnectionPool")
def test_pool_created_only_once(mock_pool):
    with patch.object(
        connection.settings,
        "DATABASE_URL",
        "postgresql://test:test@localhost/test",
    ):
        first = connection.get_pool()
        second = connection.get_pool()

        assert first is second
        mock_pool.assert_called_once()
        mock_pool.return_value.open.assert_called_once()


@patch("packages.db.connection.ConnectionPool")
def test_connection_borrowed_from_pool(mock_pool):
    with patch.object(
        connection.settings,
        "DATABASE_URL",
        "postgresql://test:test@localhost/test",
    ):
        pool = mock_pool.return_value
        expected_connection = MagicMock()

        pool.connection.return_value = expected_connection

        result = connection.get_connection()

        assert result is expected_connection
        pool.connection.assert_called_once()


@patch("packages.db.connection.ConnectionPool")
def test_pool_closed_correctly(mock_pool):
    with patch.object(
        connection.settings,
        "DATABASE_URL",
        "postgresql://test:test@localhost/test",
    ):
        pool = connection.get_pool()

        connection.close_pool()

        pool.close.assert_called_once()
        assert connection._pool is None


def test_missing_database_url():
    with patch.object(
        connection.settings,
        "DATABASE_URL",
        "",
    ):
        with pytest.raises(
            ValueError,
            match="DATABASE_URL is missing",
        ):
            connection.get_pool()


@patch("packages.db.connection.ConnectionPool")
def test_pool_recreated_after_close(mock_pool):
    with patch.object(
        connection.settings,
        "DATABASE_URL",
        "postgresql://test:test@localhost/test",
    ):
        connection.get_pool()
        connection.close_pool()
        connection.get_pool()

        assert mock_pool.call_count == 2