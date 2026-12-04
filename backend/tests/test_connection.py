import pytest

from database import connection


@pytest.fixture(autouse=True)
def clear_mongo_env(monkeypatch):
    monkeypatch.delenv("MONGO_URI", raising=False)
    monkeypatch.delenv("MONGO_DB_NAME", raising=False)
    monkeypatch.delenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", raising=False)


def test_mongo_uri_is_required():
    with pytest.raises(RuntimeError, match="MONGO_URI"):
        connection.get_mongo_uri()


def test_mongo_uri_is_read_from_environment(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "mongodb://example.test:27017")
    assert connection.get_mongo_uri() == "mongodb://example.test:27017"


def test_database_name_defaults_to_carebridge():
    assert connection.get_database_name() == "carebridge"


def test_database_name_can_be_overridden(monkeypatch):
    monkeypatch.setenv("MONGO_DB_NAME", "carebridge_test")
    assert connection.get_database_name() == "carebridge_test"


def test_server_selection_timeout_default():
    assert connection.get_server_selection_timeout_ms() == 5000


def test_server_selection_timeout_override(monkeypatch):
    monkeypatch.setenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "1500")
    assert connection.get_server_selection_timeout_ms() == 1500


def test_server_selection_timeout_rejects_non_integer(monkeypatch):
    monkeypatch.setenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "soon")
    with pytest.raises(RuntimeError, match="integer"):
        connection.get_server_selection_timeout_ms()


def test_server_selection_timeout_rejects_non_positive(monkeypatch):
    monkeypatch.setenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "0")
    with pytest.raises(RuntimeError, match="positive"):
        connection.get_server_selection_timeout_ms()
