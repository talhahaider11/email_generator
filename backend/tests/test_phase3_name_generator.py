import pytest

from app.services.name_generator import (
    FIRST_NAMES,
    LAST_NAMES,
    NameGenerator,
    make_username,
    normalize_name,
)


def test_generated_names_use_american_name_pools():
    identity = NameGenerator().generate()
    assert identity["first_name"] in FIRST_NAMES
    assert identity["last_name"] in LAST_NAMES
    assert identity["display_name"] == (
        f"{identity['first_name']} {identity['last_name']}"
    )


def test_manual_name_normalization_and_validation():
    assert normalize_name("  mary-jane  ") == "Mary-Jane"
    assert normalize_name("O'NEILL") == "O'Neill"
    with pytest.raises(ValueError):
        normalize_name("James123")


def test_bulk_generation_prevents_duplicate_display_names():
    identities = NameGenerator().generate_unique_bulk(
        count=100,
        first_name="James",
        last_name="Smith",
    )
    display_names = [identity["display_name"].casefold() for identity in identities]
    assert len(display_names) == 100
    assert len(set(display_names)) == 100
    assert all(identity["display_name"].startswith("James Smith") for identity in identities)


def test_existing_names_are_not_reused():
    identities = NameGenerator().generate_unique_bulk(
        count=3,
        first_name="James",
        last_name="Smith",
        occupied={"James Smith", "James Smith 2"},
    )
    assert identities[0]["display_name"] == "James Smith 3"


def test_username_generation_is_unique_and_normalized():
    identities = [
        {"first_name": "Mary-Jane", "last_name": "O'Neill"},
        {"first_name": "Mary-Jane", "last_name": "O'Neill"},
    ]
    usernames = NameGenerator().generate_usernames(
        identities,
        occupied={"mary.jane.o.neill"},
    )
    assert usernames == [
        "mary.jane.o.neill.2",
        "mary.jane.o.neill.3",
    ]
    assert make_username("James", "Smith") == "james.smith"
