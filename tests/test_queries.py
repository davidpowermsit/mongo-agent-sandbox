from typing import Any

import pytest
from pymongo.database import Database
from pymongo.errors import WriteError

from nosql_movies import queries

Db = Database[dict[str, Any]]


def titles(docs: list[dict[str, Any]]) -> list[str]:
    return [doc["title"] for doc in docs]


def test_titles_and_years(db: Db) -> None:
    assert queries.titles_and_years(db) == [
        {"title": "Titanic", "year": 1997},
        {"title": "Godfather", "year": 2022},
        {"title": "Redemption", "year": 2013},
        {"title": "Pulp Fiction", "year": 1994},
        {"title": "Amour", "year": 2015},
        {"title": "Love in Paris", "year": 2008},
        {"title": "Joker", "year": 2019},
        {"title": "The Forest", "year": 2019},
        {"title": "Forrest Gump", "year": 1994},
        {"title": "12 Angry Men", "year": 1957},
        {"title": "The Room", "year": 2003},
    ]


def test_movies_from_france(db: Db) -> None:
    result = queries.movies_from_country(db, "France")
    assert titles(result) == ["Amour", "Love in Paris"]


def test_rating_at_least_8(db: Db) -> None:
    result = queries.rating_at_least(db, 8)
    assert titles(result) == [
        "Pulp Fiction",
        "Love in Paris",
        "Joker",
        "Forrest Gump",
        "12 Angry Men",
    ]


def test_released_before_2000(db: Db) -> None:
    result = queries.released_before(db, 2000)
    assert titles(result) == ["Titanic", "Pulp Fiction", "Forrest Gump", "12 Angry Men"]


def test_released_2000_to_2024(db: Db) -> None:
    result = queries.released_between(db, 2000, 2024)
    assert titles(result) == [
        "Godfather",
        "Redemption",
        "Amour",
        "Love in Paris",
        "Joker",
        "The Forest",
        "The Room",
    ]


def test_france_or_india(db: Db) -> None:
    result = queries.from_countries(db, ["France", "India"])
    assert titles(result) == ["Godfather", "Amour", "Love in Paris"]


def test_not_united_states(db: Db) -> None:
    result = queries.not_from_country(db, "United States")
    assert titles(result) == ["Godfather", "Amour", "Love in Paris"]


def test_us_sorted_by_rating_desc(db: Db) -> None:
    result = queries.country_by_rating_desc(db, "United States")
    assert [(doc["title"], doc["rating"]) for doc in result] == [
        ("12 Angry Men", 9.0),
        ("Pulp Fiction", 8.9),
        ("Forrest Gump", 8.8),
        ("Joker", 8.4),
        ("Titanic", 7.9),
        ("Redemption", 6.2),
        ("The Forest", 4.8),
        ("The Room", 3.6),
    ]


def test_title_starts_with_the(db: Db) -> None:
    result = queries.title_starts_with(db, "The")
    assert titles(result) == ["The Forest", "The Room"]


def test_title_prefix_is_literal_not_regex(db: Db) -> None:
    # Unescaped, "T.e" would be a regex matching "The ...".
    assert queries.title_starts_with(db, "T.e") == []


def test_total_count(db: Db) -> None:
    assert queries.total_count(db) == 11


def test_average_rating(db: Db) -> None:
    assert queries.average_rating(db) == 7.18


def test_min_max_rating(db: Db) -> None:
    assert queries.min_max_rating(db) == (3.6, 9.0)


def test_join_users_to_movies(db: Db) -> None:
    assert queries.users_with_favourite_movie(db) == [
        {"name": "Alice", "title": "Pulp Fiction"},
        {"name": "Bob", "title": "Amour"},
        {"name": "Charlie", "title": "12 Angry Men"},
    ]


def test_embedded_user_has_movie_copy(db: Db) -> None:
    alice = db.users_embedded.find_one({"name": "Alice"})
    assert alice is not None
    assert alice["favourite_movie"]["title"] == "Pulp Fiction"


@pytest.mark.parametrize(
    "bad_movie",
    [
        {"title": "No Country", "rating": 7.0, "year": 2020},  # NOT NULL country
        {"title": "Text Year", "rating": 7.0, "year": "2020", "country": "Ireland"},
        {"title": "Int Rating", "rating": 7, "year": 2020, "country": "Ireland"},
    ],
)
def test_validator_rejects_bad_movies(db: Db, bad_movie: dict[str, Any]) -> None:
    with pytest.raises(WriteError, match="Document failed validation"):
        db.movies.insert_one(bad_movie)
