"""Vercel Blob persistence backend for CareBridge when MONGO_URI is unset.

Serializes MongoDB-compatible collections as Extended JSON into immutable
timestamped objects under ``carebridge/snapshots/`` inside a private Vercel
Blob store, backed in-process by ``mongomock``. Using immutable snapshot
pathnames with strongly consistent ``query_blobs`` prevents stale CDN reads
immediately after writes (such as sign-up followed by instant login). When
``MONGO_URI`` or ``MONGODB_URI`` is configured, CareBridge uses real MongoDB.
"""

from __future__ import annotations

import os
import threading
import time
from datetime import timezone
from uuid import uuid4

import mongomock
from bson import json_util
from vercel.blob import BlobError, BlobNotFoundError
from vercel.blob import sync as blob_sync

from database.indexes import COLLECTION_INDEXES

DB_SNAPSHOT_PREFIX = "carebridge/snapshots/"
LEGACY_SNAPSHOT_PATH = "carebridge/db-state.json"
_MAX_RETAINED_SNAPSHOTS = 3
_JSON_OPTIONS = json_util.JSONOptions(
    tz_aware=True,
    tzinfo=timezone.utc,
    datetime_representation=json_util.DatetimeRepresentation.ISO8601,
)

_LOCK = threading.RLock()
_CLIENT = None
_DB_NAME = None
_LAST_SNAPSHOT: bytes | None = None
_LAST_PATHNAME: str | None = None


def is_blob_enabled() -> bool:
    """Return True when Vercel Blob credentials are present."""
    return bool(os.getenv("BLOB_READ_WRITE_TOKEN"))


def _apply_indexes(database) -> None:
    for collection_name, indexes in COLLECTION_INDEXES.items():
        collection = database[collection_name]
        for keys, options in indexes:
            collection.create_index(keys, **options)


def _serialize_database(database) -> bytes:
    payload = {}
    for name in sorted(database.list_collection_names()):
        docs = list(database[name].find({}))
        if docs:
            payload[name] = docs
    return json_util.dumps(payload, json_options=_JSON_OPTIONS).encode("utf-8")


def _load_into_database(database, raw_bytes: bytes) -> None:
    for existing_name in list(database.list_collection_names()):
        database.drop_collection(existing_name)

    if raw_bytes:
        payload = json_util.loads(raw_bytes.decode("utf-8"), json_options=_JSON_OPTIONS)
        if isinstance(payload, dict):
            for name, docs in payload.items():
                if docs:
                    database[name].insert_many(docs)

    _apply_indexes(database)


def _latest_snapshot_blob():
    snapshots = list(blob_sync.query_blobs(prefix=DB_SNAPSHOT_PREFIX))
    if not snapshots:
        return None
    snapshots.sort(key=lambda item: item.pathname)
    return snapshots[-1]


def _prune_old_snapshots() -> None:
    snapshots = list(blob_sync.query_blobs(prefix=DB_SNAPSHOT_PREFIX))
    if len(snapshots) <= _MAX_RETAINED_SNAPSHOTS:
        return
    snapshots.sort(key=lambda item: item.pathname)
    stale_urls = [item.url for item in snapshots[:-_MAX_RETAINED_SNAPSHOTS]]
    try:
        blob_sync.delete_blob(stale_urls)
    except BlobError:
        pass


def get_blob_database(database_name: str):
    """Return the shared mongomock Database synced to private Vercel Blob."""
    global _CLIENT, _DB_NAME
    with _LOCK:
        if _CLIENT is None or _DB_NAME != database_name:
            _CLIENT = mongomock.MongoClient(tz_aware=True)
            _DB_NAME = database_name
            _apply_indexes(_CLIENT[database_name])
        return _CLIENT[database_name]


def sync_blob_database(database_name: str) -> None:
    """Refresh in-memory collections from the newest private Vercel Blob snapshot."""
    global _LAST_SNAPSHOT, _LAST_PATHNAME
    if not is_blob_enabled():
        return
    with _LOCK:
        db = get_blob_database(database_name)
        latest = _latest_snapshot_blob()
        if latest is not None:
            if latest.pathname == _LAST_PATHNAME:
                return
            try:
                raw_bytes = blob_sync.get_blob(latest.url, access="private").body
            except BlobNotFoundError:
                return
            _load_into_database(db, raw_bytes)
            _LAST_SNAPSHOT = raw_bytes
            _LAST_PATHNAME = latest.pathname
            return

        if _LAST_PATHNAME == LEGACY_SNAPSHOT_PATH:
            return
        try:
            raw_bytes = blob_sync.get_blob(LEGACY_SNAPSHOT_PATH, access="private").body
            pathname = LEGACY_SNAPSHOT_PATH
        except BlobNotFoundError:
            raw_bytes = b"{}"
            pathname = None

        if raw_bytes != _LAST_SNAPSHOT:
            _load_into_database(db, raw_bytes)
            _LAST_SNAPSHOT = raw_bytes
        _LAST_PATHNAME = pathname


def persist_blob_database(database_name: str) -> None:
    """Persist updated collections as a new immutable snapshot in private Vercel Blob."""
    global _LAST_SNAPSHOT, _LAST_PATHNAME
    if not is_blob_enabled():
        return
    with _LOCK:
        db = get_blob_database(database_name)
        new_bytes = _serialize_database(db)
        if new_bytes == _LAST_SNAPSHOT:
            return
        snapshot_path = f"{DB_SNAPSHOT_PREFIX}{time.time_ns():020d}_{uuid4().hex[:8]}.json"
        blob_sync.put_blob(
            snapshot_path,
            new_bytes,
            access="private",
            content_type="application/json",
            allow_overwrite=False,
        )
        _LAST_SNAPSHOT = new_bytes
        _LAST_PATHNAME = snapshot_path
        _prune_old_snapshots()


def put_private_file(pathname: str, raw_bytes: bytes, content_type: str) -> None:
    """Upload a binary attachment to private Vercel Blob storage."""
    blob_sync.put_blob(
        pathname,
        raw_bytes,
        access="private",
        content_type=content_type,
        allow_overwrite=True,
    )


def get_private_file(pathname: str) -> bytes | None:
    """Download a binary attachment from private Vercel Blob storage."""
    try:
        result = blob_sync.get_blob(pathname, access="private")
    except BlobNotFoundError:
        return None
    return result.body


def reset_blob_store() -> None:
    """Clear cached in-memory Blob DB state (intended for tests)."""
    global _CLIENT, _DB_NAME, _LAST_SNAPSHOT, _LAST_PATHNAME
    with _LOCK:
        if _CLIENT is not None:
            _CLIENT.close()
        _CLIENT = None
        _DB_NAME = None
        _LAST_SNAPSHOT = None
        _LAST_PATHNAME = None
