from database.collections import ALL_COLLECTIONS, CAREGIVER_LINKS, USERS
from database.indexes import COLLECTION_INDEXES
from database.schemas import (
    APPOINTMENT_STATUS_VALUES,
    CAREGIVER_LINK_STATUS_VALUES,
    COLLECTION_SCHEMAS,
    ROLE_VALUES,
)


def test_collection_names_are_unique():
    assert len(ALL_COLLECTIONS) == len(set(ALL_COLLECTIONS))


def test_every_collection_has_a_schema():
    assert set(COLLECTION_SCHEMAS) == set(ALL_COLLECTIONS)


def test_every_schema_is_a_strict_object_validator():
    for name, schema in COLLECTION_SCHEMAS.items():
        validator = schema["$jsonSchema"]
        assert validator["bsonType"] == "object", name
        assert validator["additionalProperties"] is False, name
        assert validator["required"], name
        for field in validator["required"]:
            assert field in validator["properties"], f"{name}.{field}"


def test_every_collection_has_indexes():
    assert set(COLLECTION_INDEXES) == set(ALL_COLLECTIONS)


def test_sensitive_uniqueness_indexes_are_unique():
    user_email_keys = [options for _, options in COLLECTION_INDEXES[USERS]]
    assert any(options.get("unique") for options in user_email_keys)

    pair_indexes = [
        options
        for _, options in COLLECTION_INDEXES[CAREGIVER_LINKS]
        if options.get("name") == "uniq_caregiver_links_pair"
    ]
    assert pair_indexes and pair_indexes[0]["unique"] is True


def test_role_and_link_status_values_are_explicit():
    assert ROLE_VALUES == ("patient", "caregiver", "doctor")
    assert CAREGIVER_LINK_STATUS_VALUES == ("active", "revoked")
    assert "cancelled" in APPOINTMENT_STATUS_VALUES


def test_schemas_reject_medical_advice_fields():
    medication_schema = COLLECTION_SCHEMAS["medications"]["$jsonSchema"]
    assert medication_schema["additionalProperties"] is False
    assert "diagnosis" not in medication_schema["properties"]
