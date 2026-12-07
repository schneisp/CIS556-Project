# CIS 556 Movie Database (MovieLens + IMDb)

Group project for CIS 556 Database Systems, Fall 2026. We combine MovieLens
ratings and tags with IMDb titles, people and credits in one PostgreSQL
database, write analytical queries, and measure how indexes change query speed.

Team: Kefa Kioge, Nehasai Kothapally, Spencer Schneider.

## Project structure

```
CIS556-Project/
├── README.md
├── NOTES_for_team.md          design notes and changes made during review
├── .gitignore                 keeps .env and data/ out of git
│
├── docker/
│   ├── docker-compose.yml     PostgreSQL 16.4 environment (mounts ../schema and ../data)
│   └── .env                   local only, not committed
│
├── data/                      local only, not committed (raw MovieLens + IMDb files)
│   ├── ml-25m/
│   └── imdb/
│
├── schema/
│   ├── schema.sql             final schema (baseline: primary key / unique indexes only)
│   ├── indexes.sql            the 4 tuning indexes ("after" state)
│   └── drop_indexes.sql       removes them again ("before" state)
│
├── loading/
│   ├── test-bulk-insert.py    step 1: bulk-loads the raw files into staging and intermediate tables
│   └── tables-from-raw.py     step 2: fills the final schema from the intermediate tables
│
├── queries/                   q01 ... q07, one file per analytical query
│
├── experiments/
│   ├── run_explain.py         before/after EXPLAIN ANALYZE experiment
│   └── requirements.txt
│
├── tools/
│   └── make_synthetic_data.py optional: small fake data in the same file formats, for testing
│
└── results/                   output of the final run reported in the paper
    ├── before/                one EXPLAIN ANALYZE plan per query, without the tuning indexes
    ├── after/                 the same, with the tuning indexes
    ├── summary.csv            median time per query before/after + speedup
    ├── timings.csv            every timed run
    ├── run_info.json          PostgreSQL version, settings, row counts, query parameters
    └── system specs and settings.txt   CPU, RAM and Docker details of the run machine
```

## Reproducing our results

### Prerequisites

- Docker (Docker Desktop on Windows/macOS, or Docker Engine with the Compose plugin)
- Python 3.10+ with `pip`
- About 15 GB of free disk space for the raw data plus the database

### 1. Get the data

Download the files from the sources and place them like this (decompress the IMDb `.gz` files first):

```
data/
  ml-25m/   movies.csv, ratings.csv, tags.csv, links.csv, genome-tags.csv, genome-scores.csv
  imdb/     title.basics.tsv, title.ratings.tsv, title.principals.tsv, title.crew.tsv,
            name.basics.tsv, title.akas.tsv, title.episode.tsv
```

- MovieLens 25M: https://grouplens.org/datasets/movielens/ (the `ml-25m.zip` file; if unzipping creates an extra `ml-25m` folder, move the files up one level)
- IMDb non-commercial datasets: https://developer.imdb.com/non-commercial-datasets/

### 2. Start PostgreSQL

Create `docker/.env` (choose your own password):

```
POSTGRES_USER=cis556_movies
POSTGRES_PASSWORD=change_me
POSTGRES_DB=moviedb
POSTGRES_PORT=5432
```

Then start the database:

```bash
cd docker
docker compose up -d
docker compose ps        # should show the db container as healthy
cd ..
```

### 3. Set the connection for the Python scripts

The loading and experiment scripts read the standard PostgreSQL environment
variables. Use the same values as in `docker/.env`:

```bash
export PGHOST=localhost PGPORT=5432 PGUSER=cis556_movies PGDATABASE=moviedb PGPASSWORD=change_me
pip install -r experiments/requirements.txt
```

### 4. Load the data

Run both scripts from inside `loading/` (they read the files through `../data`):

```bash
cd loading
python3 test-bulk-insert.py     # raw files -> staging -> intermediate tables
python3 tables-from-raw.py      # intermediate tables -> final schema (schema/schema.sql); prints row counts
cd ..
```

Expected row counts after step 4 (MovieLens 25M + IMDb, as used in the report):

| table | rows |
|---|---:|
| movie | 62,294 |
| person | 372,652 |
| users | 162,541 |
| genre | 19 |
| movie_genre | 107,043 |
| rating | 24,983,010 |
| tag | 1,092,579 |
| credit | 1,147,731 |
| credit_character | 576,052 |

IMDb updates its files regularly, so the IMDb-based counts may differ slightly with newer downloads.

### 5. Run the before/after index experiment

```bash
python3 experiments/run_explain.py
```

The script:
1. drops the tuning indexes (`schema/drop_indexes.sql`) and runs `VACUUM ANALYZE`;
2. runs every query in `queries/` once to warm the cache, then 5 timed runs with `EXPLAIN (ANALYZE, BUFFERS)`;
3. creates the tuning indexes (`schema/indexes.sql`) and runs `VACUUM ANALYZE`;
4. repeats the same runs.

It writes the plans to `results/before/` and `results/after/`, and the median
times to `results/summary.csv` (the table in report section 7.3). Default
query parameters are `target_user=1`, `movie_id=1` and
`person_name='Christopher Nolan'`; change them with
`--param name=value`. Other options: `--runs N`, `--only q03 q06`,
`--phase before|after`, `--out folder`.

Absolute times depend on the machine. Our final run used an 8-core VM with
31 GB RAM (details in `results/system specs and settings.txt`); compare
results by relative speedup.

## Running a single query by hand

```bash
cd docker
docker compose exec -T db psql -U cis556_movies -d moviedb < ../queries/q01_top_rated_per_genre.sql
```

Queries with parameters need `-v` after `psql`, for example `-v target_user=1`
(Q3), `-v movie_id=1` (Q5) or `-v person_name='Christopher Nolan'` (Q6).

## Common commands (run in `docker/`)

| Task | Command |
|------|---------|
| Start | `docker compose up -d` |
| Stop (keeps data) | `docker compose down` |
| SQL prompt | `docker compose exec db psql -U cis556_movies -d moviedb` |
| Full reset (deletes all data) | `docker compose down -v` then `docker compose up -d` |

## Troubleshooting

- **The container exits right away or complains about a password:** `docker/.env` is missing or has no `POSTGRES_PASSWORD`.
- **Port already in use:** change `POSTGRES_PORT` in `docker/.env` (and `PGPORT`), then run `docker compose up -d` again.
- **`No such file or directory` while loading:** run the loading scripts from inside `loading/`, and check the file names in `data/`.
- **Connection refused / password authentication failed:** check the `PG*` variables match `docker/.env`.
