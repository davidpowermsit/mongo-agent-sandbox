"""Connect to the local MongoDB using the settings in .env."""

import os
from typing import Any
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database

DB_NAME = "movies"


def get_client() -> MongoClient[dict[str, Any]]:
    """Return a client for the MongoDB started by docker compose."""
    load_dotenv()  # reads .env from the current directory (or a parent)
    user = os.environ["MONGO_ROOT_USER"]
    password = os.environ["MONGO_ROOT_PASSWORD"]
    port = os.environ.get("MONGO_PORT", "27017")
    uri = (
        f"mongodb://{quote_plus(user)}:{quote_plus(password)}@localhost:{port}/"
        "?authSource=admin"
    )
    # Fail after 3 s instead of the default 30 s if the database is not running.
    return MongoClient(uri, serverSelectionTimeoutMS=3000)


def get_db(name: str = DB_NAME) -> Database[dict[str, Any]]:
    """Return the database to work with (default: movies)."""
    return get_client()[name]
