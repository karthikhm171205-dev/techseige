"""Create or update CareBridge collections, validators and indexes."""

from typing import Iterable

from pymongo.database import Database

from database.collections import ALL_COLLECTIONS
from database.connection import get_database
from database.indexes import COLLECTION_INDEXES
from database.schemas import COLLECTION_SCHEMAS


def apply_collection_schemas(database: Database) -> Iterable[str]:
    """Create missing collections and apply JSON Schema validators.

    Existing collections are updated with ``collMod`` so the operation is safe
    to run repeatedly against development and deployed databases.
    """
    existing = set(database.list_collection_names())
    applied = []

    for name in ALL_COLLECTIONS:
        schema = COLLECTION_SCHEMAS[name]
        if name in existing:
            database.command(
                {
                    "collMod": name,
                    "validator": schema,
                    "validationLevel": "strict",
                    "validationAction": "error",
                }
            )
        else:
            database.create_collection(
                name,
                validator=schema,
                validationLevel="strict",
                validationAction="error",
            )
        applied.append(name)

    return applied


def apply_indexes(database: Database) -> None:
    """Create every declared index. MongoDB treats duplicate creation as a no-op."""
    for collection_name, indexes in COLLECTION_INDEXES.items():
        collection = database[collection_name]
        for keys, options in indexes:
            collection.create_index(keys, **options)


def setup_database(database: Database | None = None) -> Database:
    """Apply schemas and indexes, returning the database that was configured."""
    target = database if database is not None else get_database()
    apply_collection_schemas(target)
    apply_indexes(target)
    return target


def main() -> None:
    database = setup_database()
    print(f"CareBridge database configured: {database.name}")


if __name__ == "__main__":
    main()
