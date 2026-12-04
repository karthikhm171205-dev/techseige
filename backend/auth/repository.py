"""MongoDB-backed user repository for authentication."""

from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from database.collections import USERS
from database.connection import get_database


class EmailAlreadyRegistered(Exception):
    """Raised when a user document already exists for an e-mail address."""


class UserRepository:
    """Persistence operations for the ``users`` collection."""

    def __init__(self, collection=None):
        self._collection = collection

    @property
    def collection(self):
        """Return the ``users`` collection, resolving it lazily on first use."""
        if self._collection is None:
            self._collection = get_database()[USERS]
        return self._collection

    def email_exists(self, email: str) -> bool:
        return self.collection.find_one({"email": email}, {"_id": 1}) is not None

    def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str,
        role: str,
        now=None,
    ):
        """Insert a new user and return the stored document including ``_id``."""
        timestamp = now or datetime.now(timezone.utc)
        document = {
            "email": email,
            "password_hash": password_hash,
            "full_name": full_name,
            "role": role,
            "is_active": True,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        try:
            result = self.collection.insert_one(document)
        except DuplicateKeyError as exc:
            raise EmailAlreadyRegistered(email) from exc
        document["_id"] = result.inserted_id
        return document

    def find_by_email(self, email: str):
        return self.collection.find_one({"email": email})

    def find_by_id(self, user_id):
        try:
            object_id = ObjectId(str(user_id))
        except (InvalidId, TypeError):
            return None
        return self.collection.find_one({"_id": object_id})
