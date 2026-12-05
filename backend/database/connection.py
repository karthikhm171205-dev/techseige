"""MongoDB connection management for CareBridge.

The connection string and database name are read from environment variables so
that credentials are never committed. A single client is reused for the
lifetime of the process; callers must not create ad-hoc clients.
"""

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database

DEFAULT_DATABASE_NAME = "carebridge"
DEFAULT_SERVER_SELECTION_TIMEOUT_MS = 5000

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class DatabaseConfigurationError(RuntimeError):
    """Raised when required database configuration is missing or invalid."""


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise DatabaseConfigurationError(f"{name} environment variable is not set")
    return value


def get_mongo_uri() -> str:
    """Return the configured MongoDB connection string."""
    return _required_env("MONGO_URI")


def get_database_name() -> str:
    """Return the configured database name, defaulting to ``carebridge``."""
    return os.getenv("MONGO_DB_NAME") or DEFAULT_DATABASE_NAME


def get_server_selection_timeout_ms() -> int:
    """Return the server selection timeout, allowing an environment override."""
    raw_value = os.getenv("MONGO_SERVER_SELECTION_TIMEOUT_MS")
    if not raw_value:
        return DEFAULT_SERVER_SELECTION_TIMEOUT_MS
    try:
        timeout = int(raw_value)
    except ValueError as exc:
        raise RuntimeError(
            "MONGO_SERVER_SELECTION_TIMEOUT_MS must be an integer"
        ) from exc
    if timeout <= 0:
        raise RuntimeError("MONGO_SERVER_SELECTION_TIMEOUT_MS must be positive")
    return timeout


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    """Return the shared MongoDB client."""
    return MongoClient(
        get_mongo_uri(),
        serverSelectionTimeoutMS=get_server_selection_timeout_ms(),
        tz_aware=True,
    )


@lru_cache(maxsize=1)
def get_database() -> Database:
    """Return the shared CareBridge database handle."""
    return get_client()[get_database_name()]


def ping_database() -> bool:
    """Check that the configured MongoDB server is reachable."""
    get_client().admin.command("ping")
    return True


def reset_connection() -> None:
    """Close and forget the cached client. Intended for tests and shutdown."""
    if get_client.cache_info().currsize:
        get_client().close()
    get_client.cache_clear()
    get_database.cache_clear()
