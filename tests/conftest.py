from collections.abc import Iterator
from typing import Any

import pytest
from pymongo.database import Database
from pymongo.errors import PyMongoError

from nosql_movies.db import get_client
from nosql_movies.seed import seed

TEST_DB = "movies_test"  # separate from the `movies` DB you practise in


@pytest.fixture(scope="session")
def db() -> Iterator[Database[dict[str, Any]]]:
    client = get_client()
    try:
        client.admin.command("ping")
    except PyMongoError as error:
        pytest.exit(f"Cannot reach MongoDB: run `make up` first ({error})", 1)
    test_db = client[TEST_DB]
    seed(test_db)
    yield test_db
    client.drop_database(TEST_DB)
    client.close()
