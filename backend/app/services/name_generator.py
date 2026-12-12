"""American-style identity and username generation."""

import random
import re
import unicodedata
from collections.abc import Iterable


FIRST_NAMES = (
    "James", "John", "Michael", "William", "David", "Robert", "Daniel",
    "Matthew", "Christopher", "Andrew", "Joseph", "Ryan", "Brandon",
    "Tyler", "Jason",
)

LAST_NAMES = (
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis",
    "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Jackson",
    "Martin", "Lee",
)

NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z' -]{0,99}$")


def normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).strip()
    normalized = re.sub(r"\s+", " ", normalized)
    if not NAME_PATTERN.fullmatch(normalized):
        raise ValueError(
            "Names may contain only letters, spaces, apostrophes, and hyphens"
        )
    if normalized.startswith(("-", " ")) or normalized.endswith(("-", " ")):
        raise ValueError("Names cannot start or end with a hyphen or space")

    parts = []
    for word in normalized.split():
        characters = []
        for index, character in enumerate(word):
            if index == 0 or word[index - 1] in "-'":
                characters.append(character.upper())
            else:
                characters.append(character.lower())
        parts.append("".join(characters))
    return " ".join(parts)


def normalize_username(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.strip().lower())
    normalized = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    normalized = re.sub(r"[^a-z0-9]", ".", normalized)
    normalized = re.sub(r"\.{2,}", ".", normalized).strip(".")
    if not normalized:
        raise ValueError("Username must contain at least one letter or number")
    return normalized[:64]


def make_username(first_name: str, last_name: str, suffix: int | None = None) -> str:
    first = normalize_username(first_name)
    last = normalize_username(last_name)
    base = f"{first}.{last}"
    return f"{base}.{suffix}" if suffix is not None else base


class NameGenerator:
    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.SystemRandom()

    def generate(
        self,
        first_name: str | None = None,
        last_name: str | None = None,
    ) -> dict[str, str]:
        first = normalize_name(first_name) if first_name else self.rng.choice(FIRST_NAMES)
        last = normalize_name(last_name) if last_name else self.rng.choice(LAST_NAMES)
        return {
            "first_name": first,
            "last_name": last,
            "display_name": f"{first} {last}",
        }

    def generate_unique_bulk(
        self,
        count: int,
        first_name: str | None = None,
        last_name: str | None = None,
        occupied: Iterable[str] = (),
    ) -> list[dict[str, str]]:
        if count < 1:
            raise ValueError("Count must be at least 1")
        if count > 1000:
            raise ValueError("Bulk generation is limited to 1000 identities per request")

        occupied_names = {value.casefold() for value in occupied}
        identities: list[dict[str, str]] = []

        while len(identities) < count:
            identity = self.generate(first_name=first_name, last_name=last_name)
            base_display_name = identity["display_name"]
            candidate = base_display_name
            suffix = 2

            while candidate.casefold() in occupied_names:
                candidate = f"{base_display_name} {suffix}"
                suffix += 1

            occupied_names.add(candidate.casefold())
            identities.append(
                {
                    "first_name": identity["first_name"],
                    "last_name": identity["last_name"],
                    "display_name": candidate,
                }
            )

        return identities

    def generate_usernames(
        self,
        identities: Iterable[dict[str, str]],
        occupied: Iterable[str] = (),
    ) -> list[str]:
        occupied_usernames = {value.casefold() for value in occupied}
        usernames: list[str] = []

        for identity in identities:
            base = make_username(identity["first_name"], identity["last_name"])
            candidate = base
            suffix = 2
            while candidate.casefold() in occupied_usernames:
                candidate = make_username(
                    identity["first_name"],
                    identity["last_name"],
                    suffix,
                )
                suffix += 1
            occupied_usernames.add(candidate.casefold())
            usernames.append(candidate)

        return usernames
