"""Seed data, ported from the SQLite `movies` and `users` tables.

`_id` mirrors the SQLite row id, so users can reference a movie by number.
Ratings are written as floats (9.0, not 9) so MongoDB stores them as doubles:
the schema validator on `movies` rejects an int rating.
"""

from typing import TypedDict


class Movie(TypedDict):
    """A row of the SQL movies table. _id plays the role of the primary key."""

    _id: int
    title: str
    rating: float
    year: int
    country: str


class User(TypedDict):
    """A row of the SQL users table: Name, ID, movie_ID."""

    id: int
    name: str
    movie_id: int


MOVIES: list[Movie] = [
    {"_id": 1, "title": "Titanic", "rating": 7.9, "year": 1997, "country": "United States"},
    {"_id": 2, "title": "Godfather", "rating": 5.2, "year": 2022, "country": "India"},
    {"_id": 3, "title": "Redemption", "rating": 6.2, "year": 2013, "country": "United States"},
    {"_id": 4, "title": "Pulp Fiction", "rating": 8.9, "year": 1994, "country": "United States"},
    {"_id": 5, "title": "Amour", "rating": 7.2, "year": 2015, "country": "France"},
    {"_id": 6, "title": "Love in Paris", "rating": 9.0, "year": 2008, "country": "France"},
    {"_id": 7, "title": "Joker", "rating": 8.4, "year": 2019, "country": "United States"},
    {"_id": 8, "title": "The Forest", "rating": 4.8, "year": 2019, "country": "United States"},
    {"_id": 9, "title": "Forrest Gump", "rating": 8.8, "year": 1994, "country": "United States"},
    {"_id": 10, "title": "12 Angry Men", "rating": 9.0, "year": 1957, "country": "United States"},
    {"_id": 11, "title": "The Room", "rating": 3.6, "year": 2003, "country": "United States"},
]  # fmt: skip

USERS: list[User] = [
    {"id": 1, "name": "Alice", "movie_id": 4},  # Pulp Fiction
    {"id": 2, "name": "Bob", "movie_id": 5},  # Amour
    {"id": 3, "name": "Charlie", "movie_id": 10},  # 12 Angry Men
]
