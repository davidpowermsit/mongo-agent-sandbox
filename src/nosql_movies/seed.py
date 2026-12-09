"""Drop and recreate the collections with the seed data. Run: uv run seed"""

from typing import Any

from pymongo.database import Database

from nosql_movies.data import MOVIES, USERS
from nosql_movies.db import get_db

# Mirrors the SQL table: every column NOT NULL, with the same types.
# "double" and "int" are BSON types: 9 (int) would be rejected for rating.
MOVIES_VALIDATOR: dict[str, Any] = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["title", "rating", "year", "country"],
        "properties": {
            "title": {"bsonType": "string", "description": "required string"},
            "rating": {"bsonType": "double", "description": "required double"},
            "year": {"bsonType": "int", "description": "required int"},
            "country": {"bsonType": "string", "description": "required string"},
        },
    }
}


def seed(db: Database[dict[str, Any]]) -> None:
    """Load movies, users_embedded and users_referenced into db."""
    # movies: like CREATE TABLE ... NOT NULL, then INSERT.
    db.drop_collection("movies")
    db.create_collection(
        "movies",
        validator=MOVIES_VALIDATOR,
        validationLevel="strict",
        validationAction="error",
    )
    db.movies.insert_many([dict(movie) for movie in MOVIES])

    movies_by_id = {movie["_id"]: movie for movie in MOVIES}

    # Design 1, embedded: copy the favourite movie into the user document.
    # One read returns everything, but the movie data is duplicated.
    db.drop_collection("users_embedded")
    embedded = []
    for user in USERS:
        movie = movies_by_id[user["movie_id"]]
        embedded.append(
            {
                "_id": user["id"],
                "name": user["name"],
                "favourite_movie": {
                    "title": movie["title"],
                    "rating": movie["rating"],
                    "year": movie["year"],
                    "country": movie["country"],
                },
            }
        )
    db.users_embedded.insert_many(embedded)

    # Design 2, referenced: store only the movie's _id, like a SQL foreign key.
    # Join with $lookup when you need the movie.
    db.drop_collection("users_referenced")
    referenced = []
    for user in USERS:
        referenced.append(
            {"_id": user["id"], "name": user["name"], "movie_id": user["movie_id"]}
        )
    db.users_referenced.insert_many(referenced)


def main() -> None:
    db = get_db()
    seed(db)
    print(f"Seeded database '{db.name}':")
    for name in ("movies", "users_embedded", "users_referenced"):
        print(f"  {name}: {db[name].count_documents({})} documents")


if __name__ == "__main__":
    main()
