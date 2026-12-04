"""Fill the final schema (schema/schema.sql) from the intermediate tables
created by test-bulk-insert.py.

Changes by Nehasai (marked NEW / FIX below):
  * schema is read from ../schema/schema.sql instead of an embedded copy of the
    draft, so there is one schema file for Docker and for this script
  * FIX lpad(): 8-digit IMDb ids (tt10000000+) were cut down to 7 digits
  * movie keeps matched titles that have no IMDb rating (LEFT JOIN)
  * person: only people credited on a kept movie (Requirements, assumption 2),
    instead of all ~13M IMDb names
  * genre: MovieLens genres only (recommended answer to the open question)
  * credit no longer has a characters column -> credit_character, one row each
  * VACUUM ANALYZE at the end (needed before any EXPLAIN ANALYZE timing)
"""
import os
from pathlib import Path

import psycopg

DB_PARAMETERS = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": os.environ.get("PGPORT", "5432"),
    "dbname": os.environ.get("PGDATABASE", "moviedb"),
    "user": os.environ.get("PGUSER", "cis556_movies"),
    "password": os.environ.get("PGPASSWORD", ""),
}

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "schema" / "schema.sql"

# NEW: rebuild from the single team schema file
table_create = (
    "DROP TABLE IF EXISTS credit_character, credit, movie_genre, tag, rating, "
    "genre, person, users, movie CASCADE;\n" + SCHEMA_FILE.read_text()
)

insert_into_tables = """
    -- FIX: plain lpad(x, 7, '0') truncates ids with 8+ digits
    INSERT INTO movie
        SELECT ml.movieID, imdb.tconst, imdb.primarytitle, imdb.startyear, imdb.runtimeminutes, imdb.titletype,
               imdbRate.averagerating, imdbRate.numvotes
        FROM MovieLensLinks AS ml
        INNER JOIN IMDBTitleBasics AS imdb
                ON imdb.tconst = 'tt' || CASE WHEN ml.imdbId < 1000000 THEN lpad(ml.imdbId::text, 7, '0')
                                              ELSE ml.imdbId::text END
        LEFT JOIN IMDBTitleRatings AS imdbRate ON imdbRate.tconst = imdb.tconst
        GROUP BY ml.movieID, imdb.tconst, imdb.primarytitle, imdb.startyear, imdb.runtimeminutes, imdb.titletype,
                 imdbRate.averagerating, imdbRate.numvotes
        ON CONFLICT DO NOTHING;

    -- NEW: only people with a credit on a kept movie
    INSERT INTO person
        SELECT DISTINCT imdb.nconst, imdb.primaryname, imdb.birthyear, imdb.deathyear
        FROM imdbnamebasicsprofessions AS imdb
        WHERE (imdb.deathyear IS NULL OR imdb.birthyear IS NULL OR imdb.deathyear >= imdb.birthyear)
          AND imdb.nconst IN (SELECT p.nconst FROM imdbtitleprincipals p JOIN movie m ON m.imdb_id = p.tconst)
        ON CONFLICT DO NOTHING;

    INSERT INTO users
        SELECT ml.userid FROM movielensratings AS ml
        ON CONFLICT DO NOTHING;
    INSERT INTO users
        SELECT ml.userid FROM movielenstags AS ml
        ON CONFLICT DO NOTHING;

    -- NEW: MovieLens genres only; IMDb's list differs (Music/Musical, Family/Children...)
    INSERT INTO genre (genre_name)
        SELECT DISTINCT ml.genre
        FROM movielensmovies AS ml
        WHERE ml.genre <> '(no genres listed)'
        ON CONFLICT DO NOTHING;

    INSERT INTO rating
        SELECT *
        FROM movielensratings AS m
        WHERE m.movieid IN (SELECT movie_id FROM movie) AND m.userid IN (SELECT user_id FROM users)
        ON CONFLICT DO NOTHING;

    INSERT INTO tag
        SELECT *
        FROM movielenstags
        WHERE movieid IN (SELECT movie_id FROM movie)
        ON CONFLICT DO NOTHING;

    INSERT INTO movie_genre
        SELECT m.movie_id, g.genre_id
        FROM movie AS m
        INNER JOIN movielensmovies AS ml ON ml.movieid = m.movie_id
        INNER JOIN genre AS g ON g.genre_name = ml.genre
        ON CONFLICT DO NOTHING;

    -- NEW: credit without characters. IMDBTitlePrincipals has one row per
    -- character, so GROUP BY folds them back to one row per (movie, ordering).
    INSERT INTO credit
        SELECT m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job
        FROM movie AS m
        INNER JOIN imdbtitleprincipals AS imdbTP ON imdbTP.tconst = m.imdb_id
        WHERE imdbTP.nconst IN (SELECT person_id FROM person)
        GROUP BY m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job
        ON CONFLICT DO NOTHING;

    -- NEW: one row per character ('N/A' = IMDb had no character list)
    INSERT INTO credit_character
        SELECT DISTINCT c.movie_id, c.ordering, imdbTP."character"
        FROM credit AS c
        INNER JOIN movie AS m ON m.movie_id = c.movie_id
        INNER JOIN imdbtitleprincipals AS imdbTP
                ON imdbTP.tconst = m.imdb_id AND imdbTP.ordering = c.ordering
        WHERE imdbTP."character" <> 'N/A'
        ON CONFLICT DO NOTHING;
"""

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        conn.autocommit = True
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(table_create)
            cursor.execute(insert_into_tables)
            cursor.execute("VACUUM ANALYZE;")   # NEW: fresh statistics for the planner
            for t in ("movie", "person", "users", "genre", "movie_genre",
                      "rating", "tag", "credit", "credit_character"):
                cursor.execute(f"SELECT COUNT(*) FROM {t};")
                print(f"{t:18s} {cursor.fetchone()[0]:>12,}")
except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)
