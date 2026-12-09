"""The 12 SQL exercises in PyMongo. Each function shows the SQL it replaces.

Every function takes the database as an argument, so tests can pass a test DB.
Results are sorted by _id unless the SQL asks for another order: MongoDB, like
SQL, does not promise any order without a sort.
"""

import re
from typing import Any

from pymongo.database import Database

Db = Database[dict[str, Any]]
Doc = dict[str, Any]


def titles_and_years(db: Db) -> list[Doc]:
    """SELECT title, year FROM movies;"""
    # Projection = the SELECT column list. _id is included unless you exclude it.
    return list(db.movies.find({}, {"title": 1, "year": 1, "_id": 0}).sort("_id"))


def movies_from_country(db: Db, country: str) -> list[Doc]:
    """SELECT * FROM movies WHERE country = 'France';"""
    return list(db.movies.find({"country": country}).sort("_id"))


def rating_at_least(db: Db, rating: float) -> list[Doc]:
    """SELECT * FROM movies WHERE rating >= 8;"""
    return list(db.movies.find({"rating": {"$gte": rating}}).sort("_id"))


def released_before(db: Db, year: int) -> list[Doc]:
    """SELECT * FROM movies WHERE year < 2000;"""
    return list(db.movies.find({"year": {"$lt": year}}).sort("_id"))


def released_between(db: Db, first: int, last: int) -> list[Doc]:
    """SELECT * FROM movies WHERE year BETWEEN 2000 AND 2024;"""
    # BETWEEN is inclusive at both ends, so $gte and $lte.
    query = {"year": {"$gte": first, "$lte": last}}
    return list(db.movies.find(query).sort("_id"))


def from_countries(db: Db, countries: list[str]) -> list[Doc]:
    """SELECT * FROM movies WHERE country IN ('France', 'India');"""
    # Same as {"$or": [{"country": "France"}, {"country": "India"}]}.
    return list(db.movies.find({"country": {"$in": countries}}).sort("_id"))


def not_from_country(db: Db, country: str) -> list[Doc]:
    """SELECT * FROM movies WHERE country != 'United States';"""
    # Careful: $ne also matches documents with no country field at all.
    return list(db.movies.find({"country": {"$ne": country}}).sort("_id"))


def country_by_rating_desc(db: Db, country: str) -> list[Doc]:
    """SELECT * FROM movies WHERE country = 'United States' ORDER BY rating DESC;"""
    return list(db.movies.find({"country": country}).sort("rating", -1))


def title_starts_with(db: Db, prefix: str) -> list[Doc]:
    """SELECT * FROM movies WHERE title LIKE 'The%';"""
    # Anchored regex ^ = LIKE 'x%'. Unlike SQLite's LIKE, it is case-sensitive.
    # re.escape makes characters like "." or "(" in the prefix match literally.
    query = {"title": {"$regex": f"^{re.escape(prefix)}"}}
    return list(db.movies.find(query).sort("_id"))


def total_count(db: Db) -> int:
    """SELECT COUNT(*) FROM movies;"""
    return db.movies.count_documents({})


def average_rating(db: Db) -> float:
    """SELECT ROUND(AVG(rating), 2) FROM movies;"""
    # $group with _id None = one group for the whole collection (no GROUP BY).
    pipeline: list[Doc] = [
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}}},
        {"$project": {"_id": 0, "avg": {"$round": ["$avg", 2]}}},
    ]
    result = list(db.movies.aggregate(pipeline))
    average: float = result[0]["avg"]
    return average


def min_max_rating(db: Db) -> tuple[float, float]:
    """SELECT MIN(rating), MAX(rating) FROM movies;"""
    pipeline: list[Doc] = [
        {
            "$group": {
                "_id": None,
                "min": {"$min": "$rating"},
                "max": {"$max": "$rating"},
            }
        },
    ]
    result = list(db.movies.aggregate(pipeline))
    return result[0]["min"], result[0]["max"]


def users_with_favourite_movie(db: Db) -> list[Doc]:
    """Bonus JOIN on the referenced design:

    SELECT users.name, movies.title
    FROM users JOIN movies ON users.movie_ID = movies.id;
    """
    pipeline: list[Doc] = [
        {
            "$lookup": {
                "from": "movies",
                "localField": "movie_id",
                "foreignField": "_id",
                "as": "movie",
            }
        },
        {"$unwind": "$movie"},  # $lookup returns an array; one doc per match
        {"$project": {"_id": 0, "name": 1, "title": "$movie.title"}},
        {"$sort": {"name": 1}},
    ]
    return list(db.users_referenced.aggregate(pipeline))
