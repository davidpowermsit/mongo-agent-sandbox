# nosql-movies

A small, disposable sandbox for learning MongoDB by porting SQL exercises on a
`movies` table. MongoDB runs in Docker inside WSL. You practise in `mongosh`, and
the same queries are written in typed Python with PyMongo and tested with pytest.

| Piece | Version |
|---|---|
| MongoDB (Docker image) | `mongo:9.0.8-resolute` (includes mongosh 2.14.3) |
| Docker Engine / Compose | 29.10.1 / v5.8.1 (Docker's apt repo, inside WSL) |
| Python / PyMongo | 3.14 / 4.20.2 |

## Setup (once)

1. Install Docker Engine inside WSL Ubuntu (not Docker Desktop):
   ```bash
   bash scripts/install-docker.sh   # asks for your sudo password
   ```
   Then open a new terminal so your user's `docker` group membership applies.
2. Install the Python dependencies, create `.env` with a random password and pull the image:
   ```bash
   make setup
   ```
3. Start MongoDB and load the data:
   ```bash
   make seed
   ```

## Everyday commands

| Command | What it does |
|---|---|
| `make up` | Start MongoDB (waits until it is healthy) |
| `make down` | Stop MongoDB. **Your data is kept.** |
| `make seed` | Start if needed, then drop and reload `movies`, `users_embedded` and `users_referenced` |
| `make reset` | **Delete all data** (the Docker volume), start fresh and re-seed |
| `make shell` | Open `mongosh` on the `movies` database |
| `make exercises` | Run every query in `exercises/movies.mongosh.js` |
| `make test` | Run the pytest suite (uses a separate `movies_test` database) |
| `make check` | `ruff check`, `ruff format --check`, `mypy --strict` |
| `make logs` | Follow the MongoDB logs |

## Practising in mongosh

```bash
make shell
```
```js
show collections
db.movies.find({ country: "France" })
db.movies.find().sort({ rating: -1 }).limit(3)
exit
```
Python REPL: `uv run --with ipython ipython`, then
`from nosql_movies.db import get_db; db = get_db(); list(db.movies.find())`.

## What's inside

- `exercises/movies.mongosh.js`: the 12 exercises, each with the SQL in a comment,
  the mongosh query and a short note. There are also bonus examples: embedded vs
  referenced users, a `$lookup` JOIN, GROUP BY, and the validator rejecting a bad insert.
- `src/nosql_movies/queries.py`: the same 12 queries as typed PyMongo functions.
- `src/nosql_movies/seed.py`: creates the `movies` collection with a **JSON Schema
  validator** (title, rating, year and country required, with BSON types
  string/double/int/string, like `NOT NULL` columns), plus the two user designs.
- `tests/test_queries.py`: asserts the exact results of every query and the validator.

### Two ways to model "user's favourite movie"

```js
// users_embedded: the movie is copied into the user (one read, but duplicated data)
{ _id: 1, name: "Alice", favourite_movie: { title: "Pulp Fiction", rating: 8.9, year: 1994, country: "United States" } }

// users_referenced: only the movie's _id is stored (like a foreign key, join with $lookup)
{ _id: 1, name: "Alice", movie_id: 4 }
```

### The validator in action

The `movies` collection rejects documents that break its schema, just as SQL rejects
a row with a NULL in a `NOT NULL` column:

```js
// No country, and year is text: refused
db.movies.insertOne({ title: "Bad Movie", rating: 5.0, year: "2020" })
// MongoServerError: Document failed validation

// Whole-number rating without Double(): stored as an int, so also refused
db.movies.insertOne({ title: "Int Rating", rating: 9, year: 2020, country: "Ireland" })
// MongoServerError: Document failed validation

// Valid
db.movies.insertOne({ title: "Ok", rating: Double(9), year: 2020, country: "Ireland" })
// { acknowledged: true, insertedId: ObjectId('...') }
```
Run `db.getCollectionInfos({ name: "movies" })[0].options.validator` to see the schema.
Run `make seed` afterwards to remove anything you inserted.

## SQL to MongoDB cheat sheet

| SQL | MongoDB (mongosh) |
|---|---|
| table / row / column | collection / document / field |
| `SELECT * FROM movies` | `db.movies.find()` |
| `SELECT title, year FROM movies` | `db.movies.find({}, { title: 1, year: 1, _id: 0 })` |
| `WHERE country = 'France'` | `find({ country: "France" })` |
| `WHERE rating >= 8` (`>`, `<`, `<=`, `!=`) | `{ rating: { $gte: 8 } }` (`$gt`, `$lt`, `$lte`, `$ne`) |
| `WHERE a = 1 AND b = 2` | `{ a: 1, b: 2 }` |
| `WHERE a = 1 OR b = 2` | `{ $or: [{ a: 1 }, { b: 2 }] }` |
| `WHERE country IN ('France', 'India')` | `{ country: { $in: ["France", "India"] } }` |
| `WHERE year BETWEEN 2000 AND 2024` | `{ year: { $gte: 2000, $lte: 2024 } }` |
| `WHERE title LIKE 'The%'` | `{ title: /^The/ }` (case-sensitive; `/^the/i` to ignore case) |
| `WHERE country IS NULL` | `{ country: null }` (also matches a missing field) |
| `ORDER BY rating DESC` | `.sort({ rating: -1 })` |
| `LIMIT 5 OFFSET 10` | `.skip(10).limit(5)` |
| `SELECT COUNT(*)` | `db.movies.countDocuments({})` |
| `SELECT DISTINCT country` | `db.movies.distinct("country")` |
| `SELECT AVG(rating)` | `aggregate([{ $group: { _id: null, avg: { $avg: "$rating" } } }])` |
| `GROUP BY country` + `COUNT(*)` | `aggregate([{ $group: { _id: "$country", n: { $sum: 1 } } }])` |
| `HAVING COUNT(*) > 1` | add `{ $match: { n: { $gt: 1 } } }` after the `$group` |
| `JOIN movies ON users.movie_id = movies.id` | `aggregate([{ $lookup: { from: "movies", localField: "movie_id", foreignField: "_id", as: "movie" } }])` |
| `INSERT INTO ... VALUES (...)` | `db.movies.insertOne({ ... })` / `insertMany([...])` |
| `UPDATE movies SET rating = 8 WHERE ...` | `db.movies.updateMany({ ... }, { $set: { rating: 8 } })` |
| `DELETE FROM movies WHERE ...` | `db.movies.deleteMany({ ... })` |
| `CREATE TABLE ... NOT NULL` | `db.createCollection("movies", { validator: { $jsonSchema: { ... } } })` |
| `CREATE INDEX ... ON movies(year)` | `db.movies.createIndex({ year: 1 })` |

## Gotchas

- **Data persistence**: data lives in a Docker named volume inside the WSL virtual
  disk. It survives `make down`, `wsl --shutdown` and reboots. Only `make reset` (or
  `docker compose down -v`) deletes it. Unregistering the WSL distro
  (`wsl --unregister`) deletes the whole virtual disk, including this data.
- **Credentials**: the root user is created from `.env` only on the **first** start
  with an empty volume. If you change the password in `.env` afterwards, run
  `make reset`. `.env` is git-ignored; `.env.example` is the template.
- **Network**: the port is bound to `127.0.0.1` only, so nothing on your LAN can
  connect. WSL2 forwards localhost to Windows if you ever want a GUI there.
- **Port in use**: change `MONGO_PORT` in `.env`, then run `make down up`.
- **Docker service**: with systemd enabled in WSL, Docker starts when WSL starts.
  Don't install Docker Desktop alongside it.
- **Memory**: MongoDB's cache is capped at 0.25 GB in `docker-compose.yml`.
- **Numbers and types**: the validator wants `rating` as a *double* and `year` as an
  *int*. Both Python and mongosh store a whole number like `9` as an int, so write
  `9.0` in Python and `Double(9)` in mongosh. `year: 2020` is fine as it is. See the end
  of `exercises/movies.mongosh.js`.
- **Upgrades**: the image tag is pinned. To upgrade, edit it in `docker-compose.yml`.
  To stop `apt upgrade` from moving Docker itself:
  `sudo apt-mark hold docker-ce docker-ce-cli`.

## Removing everything

```bash
docker compose down -v                    # remove container + data volumes
docker image rm mongo:9.0.8-resolute
cd .. && rm -rf nosql-movies
```
