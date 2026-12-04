import mongomock
import pytest

from app import create_app


@pytest.fixture
def app():
    return create_app(
        {
            "TESTING": True,
            "DB": mongomock.MongoClient().carebridge,
            "JWT_SECRET_KEY": "carebridge-test-secret-key-32-bytes-min",
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()
