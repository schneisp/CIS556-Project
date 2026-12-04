# Nehasai: schema, indexes and experiments (Dec 3)

Everything here was tested end to end on synthetic data in the real MovieLens/IMDb file formats (3.4M ratings, PostgreSQL 16): Spencer's two loading scripts (with the fixes below), then the schema, then `run_explain.py` for the before/after runs on all of Kefa's queries.

## Where the files go

| File | Repo path | What it is |
|---|---|---|
| schema/schema.sql | `schema/schema.sql` | final schema (Kefa's draft + review fixes); Docker runs it on first start |
| schema/indexes.sql | `schema/indexes.sql` | the 4 tuning indexes (the "still to be written" file in the README) |
| schema/drop_indexes.sql | `schema/drop_indexes.sql` | back to the baseline, so the experiment can be repeated |
| queries/q06_person_filmography.sql | replaces the current one | reads characters from the new credit_character table |
| experiments/run_explain.py | `experiments/` | automates README Workflow steps 2-4 |
| loading/*.py | replaces Spencer's two files | see "For Spencer"; `spencer_changes.diff` shows every line changed |
| tools/make_synthetic_data.py | optional | fake data in the real formats, for testing without the 25M files |

## For Kefa: schema changes (`schema/changes_from_kefa_draft.diff`)

1. `credit.characters` held a JSON list (`["Woody","Buzz"]`), which isn't atomic and so fails 1NF. It moved to `credit_character(movie_id, ordering, character_name)`. Only q06 used it; the updated q06 rebuilds the comma list.
2. New CHECK: IMDb avg rating and vote count are both NULL or both present.
3. Loading notes fixed: `lpad(x, 7, '0')` truncates 8-digit IMDb ids (tt10000000+).
4. Open questions in the ER doc, with my recommendations (please confirm and log them in Meeting Notes):
   - genres from MovieLens only;
   - credit from title.principals only (title.crew not loaded);
   - unmatched movies dropped.

All names your queries use are unchanged, and q01–q07 all run.

## For Spencer: loader fixes (`loading/spencer_changes.diff`)

1. **Bug: `LIKE '%\N%'` matches any value with a capital N.** In LIKE, `\` escapes the next character, so the pattern means "contains N". Characters like "Neo" or "Nick" became N/A, any `job` containing N became NULL, and akas regions like NZ became NULL. All 17 checks are now `= '\N'`. Verified: "Neo" now survives the load.
2. `tables-from-raw.py` now reads `../schema/schema.sql` instead of an embedded copy of the old draft. It loads `credit` without characters and fills `credit_character`.
3. lpad fix for 8-digit IMDb ids.
4. Movie matching uses LEFT JOIN title.ratings, so matched movies without an IMDb rating are kept.
5. Only credited people go into `person` (Requirements assumption 2), instead of all ~13M IMDb names.
6. Genres come from MovieLens only. Loading both lists created near-duplicates (Music/Musical) in Q01.
7. VACUUM ANALYZE at the end; it's required before timing.
8. Password and host come from PG* environment variables (`PGPASSWORD`), not `abc123` in the code. Also removed the unused `from docutils.writers import null` import, which crashes on machines without docutils.
9. **Docker path:** the compose file is in `docker/`, so `./schema/schema.sql` and `./data` resolve to `docker/schema` and `docker/data`. Either move `docker-compose.yml` to the repo root (as the README describes) or change the mounts to `../schema/...` and `../data`.

## Running the experiment (final timings)

```bash
pip install -r experiments/requirements.txt
export PGHOST=localhost PGPORT=5432 PGUSER=cis556_movies PGPASSWORD=... PGDATABASE=moviedb
python3 experiments/run_explain.py            # before -> create indexes -> after, 5 runs each
```

Defaults: `target_user=1`, `movie_id=1`, `person_name=Christopher Nolan` (override with `--param name=value`). The script writes `results/before/*.txt` and `results/after/*.txt` (one plan per query), `results/summary.csv` (the table for report §7.3), `timings.csv` and `run_info.json` (machine + settings).

Synthetic-data test (NOT for the report; the shape should be similar on real data):

| Query | Before ms | After ms | Speedup |
|---|---:|---:|---:|
| q01 top-rated per genre | 763 | 737 | 1.0x |
| q02 most active directors | 67 | 60 | 1.1x |
| q03 similar users | 449 | 283 | 1.6x |
| q04a trend by year | 1934 | 1650 | 1.2x |
| q04b trend by decade | 664 | 692 | 1.0x |
| q05 movie details | 274 | 14 | 20x |
| q06 person filmography | 19 | 0.1 | ~190x |
| q07 MovieLens vs IMDb | 726 | 664 | 1.1x |
