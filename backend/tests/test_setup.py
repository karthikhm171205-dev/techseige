from database.collections import ALL_COLLECTIONS, USERS
from database.indexes import COLLECTION_INDEXES
from database.schemas import COLLECTION_SCHEMAS
from database.setup import apply_collection_schemas, apply_indexes, setup_database


class FakeCollection:
    def __init__(self):
        self.created_indexes = []

    def create_index(self, keys, **options):
        self.created_indexes.append((keys, options))


class FakeDatabase:
    name = "carebridge_test"

    def __init__(self, existing=()):
        self.existing = set(existing)
        self.created_collections = []
        self.commands = []
        self.collections = {}

    def list_collection_names(self):
        return list(self.existing)

    def create_collection(self, name, **options):
        self.created_collections.append((name, options))
        self.existing.add(name)

    def command(self, command):
        self.commands.append(command)

    def __getitem__(self, name):
        if name not in self.collections:
            self.collections[name] = FakeCollection()
        return self.collections[name]


def test_missing_collections_are_created_with_validators():
    database = FakeDatabase()

    applied = apply_collection_schemas(database)

    assert tuple(applied) == ALL_COLLECTIONS
    assert {name for name, _ in database.created_collections} == set(ALL_COLLECTIONS)
    for name, options in database.created_collections:
        assert options["validator"] == COLLECTION_SCHEMAS[name]
        assert options["validationAction"] == "error"


def test_existing_collections_are_updated_with_collmod():
    database = FakeDatabase(existing=(USERS,))

    apply_collection_schemas(database)

    assert USERS not in {name for name, _ in database.created_collections}
    assert database.commands[0]["collMod"] == USERS
    assert database.commands[0]["validator"] == COLLECTION_SCHEMAS[USERS]


def test_all_indexes_are_created():
    database = FakeDatabase(existing=ALL_COLLECTIONS)

    apply_indexes(database)

    expected = sum(len(indexes) for indexes in COLLECTION_INDEXES.values())
    actual = sum(
        len(collection.created_indexes)
        for collection in database.collections.values()
    )
    assert actual == expected


def test_setup_database_applies_schemas_and_indexes():
    database = FakeDatabase()

    result = setup_database(database)

    assert result is database
    assert database.created_collections
    assert database.collections
