# Plan: NoSQL learning sandbox (MongoDB): `~/projects/nosql-movies`

## Context
David wants a small, throwaway project for learning NoSQL by porting his SQLite `movies` exercises to MongoDB. It needs one-command start/stop/reset, mongosh for practice, seed data, a schema validator, the 12 exercises side by side in SQL and mongosh, typed PyMongo versions with pytest, and a README with a cheat table.

## What I found (read-only checks, 2026-12-09)
| Item | State |
|---|---|
| OS | **Ubuntu 26.04.1 LTS (resolute)**, x86_64, WSL2, **systemd enabled** |
| RAM / disk | 7.4 GiB / 948 GB free |
| docker, docker compose | **not installed** |
| mongosh, mongod | **not installed** |
| uv | 0.13.7 ✓ |
| Python 3.14 | 3.14.10 (uv-managed) ✓ |
| ruff ✓, git ✓, make ✓; mypy and sqlite3 not global | mypy goes in as a project dev dependency; sqlite3 isn't needed |

**Versions from official sources, checked today:**
- MongoDB: the current stable series is **9.0**. The release notes list **9.0.8** as the latest release and 9.0.9 as "upcoming", even though a 9.0.9 image appeared on Docker Hub today. Support for Ubuntu 26.04 was added in 9.0.4.
- Docker image: **`mongo:9.0.8-resolute`**. This Linux tag exists for amd64 and arm64 and ships mongosh. I'm pinning 9.0.8 rather than the 9.0.9 tag published today.
- Docker Engine **29.10.1** and Compose plugin **v5.8.1**. Docker's apt repo officially supports Ubuntu 26.04.
- mongosh **2.14.3**. It comes inside the image, so there's no separate install.
- PyMongo **4.20.2**. It needs Python 3.11 or newer and ships cp314 wheels, so 3.14 is supported. It works with MongoDB 9.0.

## 1. Database choice: MongoDB
MongoDB is a document store. A SQL row maps directly to a JSON-like document. It has a rich ad-hoc query language (filters, sorting, aggregation, and `$lookup` for joins) and an optional JSON Schema validator. All 12 of your SQL exercises have a direct equivalent. It's also the NoSQL database you're most likely to meet in courses and jobs.
- **Redis**: a key-value store. There's no ad-hoc querying like `WHERE country = 'France'`, so you'd have to build indexes by hand.
- **Cassandra**: you design tables around queries you know in advance. Filtering on a column that isn't a key is discouraged, and joins and OR filters aren't supported. That's a poor fit for exploring.
- **CouchDB**: a document store too, but you query it through map/reduce views or Mango over HTTP. It's less common and has a thinner Python and learning ecosystem.
- **DynamoDB Local**: key-value and document with partition and sort keys. Scans with filters are awkward, and it ties you to AWS concepts.

## 2. Install method: (a) Docker Engine in WSL with docker compose ✅
| | Reproducible | Reset/teardown | Footprint | Offline |
|---|---|---|---|---|
| **(a) Docker Engine and compose** | ✅ pinned image, `docker-compose.yml` in git | ✅ `down -v` wipes it cleanly | ~1 GB image and volume, can be removed completely | ✅ after the first pull |
| (b) native apt `mongodb-org` | ⚠️ system-wide, one version per machine | ⚠️ stop the service and delete `/var/lib/mongodb` by hand | system service is always installed | ✅ |
| (c) Atlas free tier | ⚠️ cloud state isn't in git | ⚠️ through a web UI | none locally | ❌ needs internet and an account, outside your machine |

Docker also teaches a skill you can reuse. There's nothing on Windows: Docker Engine comes from Docker's own apt repo inside WSL, not Docker Desktop.

**Install steps** (each one needs your sudo password, and I'll run them only after you approve):
1. Add Docker's GPG key to `/etc/apt/keyrings/docker.asc` and the deb822 `docker.sources` file, following docs.docker.com/engine/install/ubuntu.
2. Run `apt list --all-versions docker-ce`, then install `docker-ce` and `docker-ce-cli` pinned to 29.10.1, plus `containerd.io`, `docker-buildx-plugin` and `docker-compose-plugin`.
3. Run `sudo usermod -aG docker $USER`, then open a new shell. Note: membership in the docker group is effectively root access. That's normal for a dev box.
4. Check with `docker run --rm hello-world` and `docker compose version`.

## 3. Project layout (new standalone git repo, separate from `sandbox`)
```
nosql-movies/
├── .gitignore            # .venv, __pycache__, .env, .mypy_cache, .ruff_cache, .pytest_cache
├── .python-version       # 3.14
├── .env.example          # MONGO_ROOT_USER / MONGO_ROOT_PASSWORD / MONGO_URI template (committed)
├── .env                  # your real values (git-ignored), created by `make setup`
├── docker-compose.yml    # mongo:9.0.8-resolute, port 127.0.0.1:27017, named volume, healthcheck,
│                         #   WiredTiger cache capped at 0.25 GB, ./exercises mounted read-only
├── Makefile              # setup / up / down / reset / seed / shell / exercises / test / check / logs / help
├── pyproject.toml        # pymongo==4.20.2; dev: pytest, ruff, mypy (pinned via uv.lock);
│                         #   ruff and mypy strict config; requires-python >=3.14,<3.15
├── uv.lock               # committed, for exact reproducibility
├── README.md             # setup, start/stop/reset, mongosh, SQL→MongoDB cheat table, gotchas
├── src/nosql_movies/
│   ├── __init__.py
│   ├── data.py           # the 11 movies and 3 users as typed constants (TypedDict)
│   ├── db.py             # get_client() / get_db(): reads MONGO_URI from the environment or .env
│   ├── seed.py           # drop and recreate: movies (with $jsonSchema validator), users_embedded,
│   │                     #   users_referenced; entry point `uv run seed`
│   └── queries.py        # 12 plain typed functions, one per exercise (plus a $lookup join)
├── exercises/
│   └── movies.mongosh.js # 12 numbered blocks: SQL in a comment, the mongosh query, a 1-line note;
│                         #   plus embedded vs referenced users and a $lookup JOIN demo
└── tests/
    ├── conftest.py       # session fixture: seeds a separate `movies_test` DB, drops it afterwards
    └── test_queries.py   # one test per query with exact expected results
```
Code style: plain functions and loops, no generic abstractions, per your saved preference. Nothing machine-specific goes in committed files: no hostnames, no Windows paths, and credentials only in `.env`.

### Data design
- **movies**: `_id` takes the integers 1–11, mirroring the SQLite rowid, so references are easy to read. Fields are `title` (string), `rating` (**double**), `year` (**int**) and `country` (string).
- **Validator** (`validationLevel: strict`, `validationAction: error`): `required: [title, rating, year, country]` with `bsonType` string/double/int/string. This mirrors NOT NULL plus the column types. The README shows a rejected insert, for example a missing `country` or `year: "2020"`.
- **users_embedded**: `{_id: 1, name: "Alice", favourite_movie: {title, year, rating, country}}`. One read gets everything, but the data is duplicated.
- **users_referenced**: `{_id: 1, name: "Alice", movie_id: 4}`. This is like the SQL foreign key, and you join with `$lookup`.
- Gotcha I'll handle: Python `9` would be stored as an int and fail the double check, so the seed uses `9.0`. In mongosh a bare `9` is already a double, but `year` needs `NumberInt(...)` there.

### The 12 queries (mongosh form; the Python versions mirror them)
1 `find({}, {title:1, year:1, _id:0})` · 2 `{country:"France"}` · 3 `{rating:{$gte:8}}` · 4 `{year:{$lt:2000}}` · 5 `{year:{$gte:2000,$lte:2024}}` · 6 `{country:{$in:["France","India"]}}` · 7 `{country:{$ne:"United States"}}` · 8 `find({country:"United States"}).sort({rating:-1})` · 9 `{title:/^The/}` · 10 `countDocuments({})` · 11 `aggregate([{$group:{_id:null, avg:{$avg:"$rating"}}}, {$project:{avg:{$round:["$avg",2]}}}])` → 7.18 · 12 `$group` with `$min`/`$max` → 3.6 / 9.0

## 4. Makefile commands
- `make setup`: runs `uv sync`, copies `.env.example` to `.env` if it's missing, then `docker compose pull`
- `make up` / `make down`: start (waits for the healthcheck) and stop. **Data persists** in the named volume.
- `make seed`: `uv run seed`, which is idempotent (it drops and recreates the collections)
- `make reset`: `docker compose down -v`, then `up` and `seed`, which wipes back to a clean state
- `make shell`: `docker compose exec mongo mongosh` authenticated into the `movies` DB
- `make exercises`: runs `exercises/movies.mongosh.js` and prints every result
- `make test`: `uv run pytest`. `make check`: `ruff check`, `ruff format --check` and `mypy --strict`.

"Fresh clone, one setup command, one seed command" means `make setup && make up && make seed`. I'll also have `make seed` start the database if it isn't running, so it really is two commands.

## 5. Verification (output shown to you at the end)
1. `docker --version`, `docker compose version`, `docker compose ps` showing the container healthy
2. `make seed`, then mongosh `db.movies.countDocuments()` → 11, `db.users_embedded.find()`, `db.users_referenced.aggregate($lookup)`
3. A deliberately bad insert in mongosh is rejected with `Document failed validation`
4. `make exercises` prints all 12 results
5. Persistence: `make down && make up`, and the count is still 11. Then `make reset` and it's back to the seed state.
6. `uv run pytest -v`, `uv run ruff check`, `uv run mypy --strict src tests`, all green
7. A fresh-clone test: `git clone` into the scratchpad, then `make setup && make seed && make test`
8. Initial git commit on `main` (local only, no remote created)

## 6. Risks and gotchas (also in the README)
- **WSL networking**: the port is bound to `127.0.0.1` only, so it isn't exposed on your LAN. WSL2 forwards localhost to Windows by default if you ever want a GUI there.
- **Persistence**: the data lives in a Docker named volume inside the WSL virtual disk. It survives `make down`, `wsl --shutdown` and reboots, and goes away only with `make reset` or `down -v`. Unregistering the WSL distro deletes it.
- **Docker service**: with systemd enabled, the docker daemon starts automatically when WSL boots. Don't install Docker Desktop alongside it.
- **Auth**: a root user is created from `.env` **only on the first start of an empty volume**. If you change the password later, you need `make reset`. `.env` is git-ignored.
- **Port 27017 conflicts**: if something else is using the port, the port is configurable in `.env`.
- **Memory**: MongoDB's default cache is about half of RAM. I cap it at 0.25 GB to keep WSL light.
- **Types**: int vs double vs NumberInt, as covered under the validator above.
- **Pinning**: `9.0.8-resolute` stays fixed until you bump it on purpose. The engine packages are apt-pinned at install time, and `apt upgrade` can move them later unless you hold them. I'll mention `apt-mark hold` as an option.

## Changes since approval
*Added after implementation. Everything above this section is the plan exactly as approved.*

**Corrections to the plan**
- **mongosh number types** (§3 Data design): the plan says a bare `9` is a double in mongosh and `year` needs `NumberInt(...)`. Testing against the server showed the opposite: mongosh stores whole numbers such as `9` and `2020` as **int**. So `year: 2020` works as written, and a whole-number `rating` needs `Double(9)`. The exercises file and README use the corrected form.

**Design changes**
- **No `MONGO_URI`** (§3 `.env.example`, `db.py`): `.env` holds `MONGO_ROOT_USER`, `MONGO_ROOT_PASSWORD` and `MONGO_PORT`. `db.py` builds the localhost URI from them and URL-escapes the credentials, so there is one less value to keep in sync. Kept by decision after the plan review.
- **`make setup` generates a random password** (§4): instead of copying `.env.example` with its placeholder, setup writes a random password into `.env` and sets the file to mode 600.
- **Named `/data/configdb` volume** (§3 `docker-compose.yml`): the image declares a second data directory. Left unnamed, it leaked an orphan volume on every restart, so it now has a named volume (`mongo-config`). `make reset` still removes it.
- **`restart: unless-stopped`** on the container, so a running database comes back after WSL or Docker restarts.
- **Docker version lookup** (§2 step 2): `apt-cache madison` instead of `apt list --all-versions`, with the same result. `hello-world` runs with `sudo` because the docker group only applies in a new shell.

**Fixes found during verification**
- `make shell` and `make exercises` printed the database password. Those commands are no longer echoed, and the password was rotated. The password is still passed to mongosh as a `-p` argument, so any local user running `ps` could see it while mongosh runs. That is accepted for a single-user, localhost-only sandbox.
- `title_starts_with` escapes its prefix with `re.escape`, so characters like `.` match literally.

**Additions**
- `scripts/install-docker.sh`: §2's install steps as a script you can rerun, including `systemctl enable --now docker`.
- `python-dotenv` runtime dependency, which loads `.env` for the Python code.
- Extra exercises: GROUP BY and the validator rejecting an insert. Extra tests: three validator rejections, the embedded design, the literal title prefix. 18 tests in total.
- README section "The validator in action" with examples checked against the server, and a note that `wsl --unregister` deletes the data.
- Stricter ruff rules: `N`, `C4`, `RET`, `PT`, `PTH`, `RUF`, `PL`, with `PLR2004` off in `tests/`.
- `.claude/agents/plan-reviewer.md`: a read-only subagent that compares code changes with a plan in `docs/plans/`.

**Verification status (§5):** all steps done. Container healthy on 127.0.0.1; seed counts 11/3/3; all exercises correct (average 7.18, min/max 3.6/9); validator rejections; persistence across restart and reset; pytest, ruff and `mypy --strict` clean; fresh clone works with `make setup` then `make seed`; commits on `main`, no remote.
