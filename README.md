# CIS 556 Movie Database (MovieLens + IMDb)

Group project for CIS 556 Database Systems, Fall 2026. We combine MovieLens
ratings and tags with IMDb titles, people and crew in one PostgreSQL database,
write analytical queries, and measure how indexes change query speed.

Team: Kefa Kioge, Nehasai Kothapally, Spencer Schneider. Final submission: Dec 7, 2026.

## Project structure

```
cis556-movies/
├── README.md
├── .gitignore               keeps .env and data/ out of git
├── .env                     local only, not committed
├── docker-compose.yml       shared PostgreSQL environment
│
├── data/                    local only, not committed
│   ├── ml-25m/
│   └── imdb/
│
├── schema/
│   ├── schema.sql           baseline tables, runs automatically on first start
│   └── indexes.sql          tuning indexes, run by hand after the baseline is measured
│
├── loading/
│   └── load.sql             staging tables, cleaning, load into the schema
│
├── queries/
│   └── q01_..., q02_...     one file per analytical query
│
└── results/
    ├── before/              EXPLAIN ANALYZE output before the indexes
    └── after/               EXPLAIN ANALYZE output after the indexes
```

- `.env` holds your local settings (user, password, database name, port). It is different on each machine and must never be committed.
- `docker-compose.yml` defines the shared PostgreSQL environment. Everyone uses the same file.
- `data/` holds the raw MovieLens and IMDb files. They are large, so they are shared through the team Google Drive folder and are not committed.
- `schema/schema.sql` creates all the tables. Docker runs it automatically the first time the database starts. `schema/indexes.sql` is kept separate on purpose so the before/after experiments can be repeated.
- `loading/load.sql` is the one place for cleaning and loading the raw data.
- `queries/` has one file per query so each can be run and timed on its own.
- `results/` keeps the saved plan outputs that the final report refers to.

Files still to be written: `schema/indexes.sql` (Nehasai) and `loading/load.sql` (Spencer).

## Prerequisites

- Docker Desktop (Windows users: with the WSL 2 backend) or Docker Engine with the Compose plugin
- About 10 GB of free disk space for the full MovieLens 25M and IMDb data plus the database

## Quick start

1. Open a terminal in the `cis556-movies/` folder (Windows users: a WSL terminal).
2. Create a file named `.env` in that folder with this content, and choose your own password:

   ```
   POSTGRES_USER=cis556_movies
   POSTGRES_PASSWORD=change_me
   POSTGRES_DB=moviedb
   POSTGRES_PORT=5432
   ```

   If another PostgreSQL already uses port 5432 on your machine, change
   `POSTGRES_PORT` (for example to 5433).

3. Put the data files in `data/` (see "Getting the data").
4. Make sure `schema/schema.sql` exists.
5. Start the database:

   ```
   docker compose up -d
   ```

6. Check that it is healthy:

   ```
   docker compose ps
   ```

7. Open a SQL prompt:

   ```
   docker compose exec db psql -U cis556_movies -d moviedb
   ```

   (Use the values from your `.env` if you changed the user or database name.)

## Getting the data

Download the files from the team Google Drive folder (`raw-data`), or directly
from the sources, and place them like this:

```
data/
  ml-25m/     MovieLens 25M: movies, ratings, tags, links (.csv)
  imdb/       title.basics, title.ratings, title.principals, title.crew, name.basics (.tsv)
```

Sources:
- MovieLens: https://grouplens.org/datasets/movielens/
- IMDb non-commercial datasets: https://developer.imdb.com/non-commercial-datasets/

The `data/` folder is visible inside the container as `/data` (read-only), so
loading scripts can use `COPY ... FROM '/data/ml-25m/ratings.csv'`. Decompress
the IMDb `.gz` files first.

## Workflow

1. Start the database and load the data (`loading/load.sql`).
2. Run each query in `queries/` and save its EXPLAIN ANALYZE output in `results/before/`.
3. Create the tuning indexes (`schema/indexes.sql`), run `ANALYZE`, and repeat step 2, saving to `results/after/`.
4. Compare the timings and write up the speedups in the report.

Run one query and save its plan (run from the project root in a bash or WSL terminal):

```
( echo 'EXPLAIN (ANALYZE, BUFFERS)'; cat queries/q01_top_rated_per_genre.sql ) \
  | docker compose exec -T db psql -U cis556_movies -d moviedb \
  > results/before/q01.txt
```

Queries with parameters need a `-v` option after `psql`, for example
`-v target_user=1` (Q3), `-v movie_id=1` (Q5), or `-v person_name='Christopher Nolan'` (Q6).

## Common commands

| Task | Command |
|------|---------|
| Start | `docker compose up -d` |
| Stop (keeps data) | `docker compose down` |
| Watch logs | `docker compose logs -f db` |
| SQL prompt | `docker compose exec db psql -U cis556_movies -d moviedb` |
| Run a SQL file | `docker compose exec -T db psql -U cis556_movies -d moviedb < queries/FILE.sql` |
| Full reset (deletes all data) | `docker compose down -v` then `docker compose up -d` |

`schema/schema.sql` only runs automatically the first time, when the data
volume is empty. After changing the schema, do a full reset to rebuild.

## Team rules

- Everyone uses the same `docker-compose.yml`. Tell the team before changing the PostgreSQL version or server settings.
- Do not commit `.env` or the `data/` folder.
- Take the "before indexes" results first, and only then create the tuning indexes.
- Compare experiments by relative speedup. The final reported timings are run on one designated machine (to be decided).
- Record decisions in the team's Meeting Notes and Decisions doc (in the Drive folder).

## Troubleshooting

- **The container exits right away or complains about a password:** your `.env` file is missing or has no `POSTGRES_PASSWORD`. Create it as described above.
- **Port already in use:** change `POSTGRES_PORT` in `.env`, then run `docker compose up -d` again.
- **Tables are missing:** the schema only runs on a fresh volume. Run a full reset (see the table above).
- **Cannot read files in /data:** check that the files are inside the project's `data/` folder and that Docker Desktop has permission to share that drive.
- **Out of memory while loading ratings:** close other programs, or lower `shared_buffers` and `work_mem` in `docker-compose.yml` after telling the team.
