from io import StringIO

import psycopg
import csv
from datetime import datetime, timezone
from docutils.writers import null

DB_PARAMETERS = {
    "host": "localhost",
    "port": "5432",
    "dbname": "moviedb",
    "user": "cis556_movies",
    "password": "abc123",
}

table_create = """
    -- =====================================================================
-- CIS 556 Movie Database (MovieLens + IMDb) - PostgreSQL schema
-- Author: Kefa Kioge    Status: DRAFT for review by Nehasai
-- Source: ER Diagram document. Requires PostgreSQL 10 or newer.
--
-- This is the BASELINE schema: only primary key and unique indexes
-- (which PostgreSQL creates automatically). Extra indexes for tuning
-- are listed at the bottom, commented out, so the "before" EXPLAIN
-- ANALYZE measurements are taken without them.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Optional clean rebuild (uncomment to wipe everything and start over)
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS credit, movie_genre, tag, rating, genre, person, users, movie CASCADE;


-- ---------------------------------------------------------------------
-- Core entities
-- ---------------------------------------------------------------------

CREATE TABLE movie (
    movie_id         INTEGER      PRIMARY KEY,               -- MovieLens movie id
    imdb_id          TEXT         NOT NULL UNIQUE,           -- e.g. tt0114709 (links file gives the number only)
    title            TEXT         NOT NULL,
    release_year     INTEGER,
    runtime_minutes  INTEGER,
    title_type       TEXT,                                   -- IMDb titleType
    imdb_avg_rating  NUMERIC(3,1),                           -- IMDb scale, 1 to 10
    imdb_num_votes   INTEGER,
    CONSTRAINT movie_imdb_id_format  CHECK (imdb_id ~ '^tt[0-9]+$'),
    CONSTRAINT movie_year_range      CHECK (release_year IS NULL OR release_year BETWEEN 1870 AND 2100),
    CONSTRAINT movie_runtime_pos     CHECK (runtime_minutes IS NULL OR runtime_minutes > 0),
    CONSTRAINT movie_imdb_rating_rng CHECK (imdb_avg_rating IS NULL OR imdb_avg_rating BETWEEN 1 AND 10),
    CONSTRAINT movie_imdb_votes_pos  CHECK (imdb_num_votes IS NULL OR imdb_num_votes >= 0)
);

CREATE TABLE person (
    person_id   TEXT     PRIMARY KEY,                        -- IMDb nconst, e.g. nm0000093
    name        TEXT     NOT NULL,
    birth_year  INTEGER,
    death_year  INTEGER,
    CONSTRAINT person_id_format  CHECK (person_id ~ '^nm[0-9]+$'),
    CONSTRAINT person_years_ok   CHECK (death_year IS NULL OR birth_year IS NULL OR death_year >= birth_year)
);

-- Named users because USER is a reserved word in PostgreSQL
CREATE TABLE users (
    user_id  INTEGER  PRIMARY KEY                            -- MovieLens user id (anonymous)
);

CREATE TABLE genre (
    genre_id    INTEGER  GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    genre_name  TEXT     NOT NULL UNIQUE
);


-- ---------------------------------------------------------------------
-- Linking tables (many-to-many relationships)
-- ---------------------------------------------------------------------

CREATE TABLE rating (
    user_id   INTEGER      NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    movie_id  INTEGER      NOT NULL REFERENCES movie (movie_id) ON DELETE CASCADE,
    rating    NUMERIC(2,1) NOT NULL,
    rated_at  TIMESTAMP    NOT NULL,                         -- store in UTC
    PRIMARY KEY (user_id, movie_id),
    CONSTRAINT rating_value_chk CHECK (rating BETWEEN 0.5 AND 5.0 AND rating * 2 = TRUNC(rating * 2))
);

CREATE TABLE tag (
    user_id    INTEGER    NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    movie_id   INTEGER    NOT NULL REFERENCES movie (movie_id) ON DELETE CASCADE,
    tag_text   TEXT       NOT NULL,
    tagged_at  TIMESTAMP  NOT NULL,                          -- store in UTC
    PRIMARY KEY (user_id, movie_id, tag_text)
);

CREATE TABLE movie_genre (
    movie_id  INTEGER  NOT NULL REFERENCES movie (movie_id) ON DELETE CASCADE,
    genre_id  INTEGER  NOT NULL REFERENCES genre (genre_id) ON DELETE CASCADE,
    PRIMARY KEY (movie_id, genre_id)
);

CREATE TABLE credit (
    movie_id    INTEGER  NOT NULL REFERENCES movie (movie_id) ON DELETE CASCADE,
    ordering    INTEGER  NOT NULL,                           -- billing order within the movie (IMDb)
    person_id   TEXT     NOT NULL REFERENCES person (person_id) ON DELETE CASCADE,
    category    TEXT     NOT NULL,                           -- actor, actress, director, writer, ...
    job         TEXT,
    characters  TEXT,
    PRIMARY KEY (movie_id, ordering),
    CONSTRAINT credit_ordering_pos CHECK (ordering > 0)
);


-- ---------------------------------------------------------------------
-- Loading notes (for Spencer)
-- ---------------------------------------------------------------------
-- 1. Load parents before children, in this order:
--      users, genre, movie, person, movie_genre, rating, tag, credit
-- 2. Load raw files into staging tables first, then INSERT ... SELECT into
--    these tables after cleaning. Do not COPY raw files straight in.
-- 3. IMDb files use \\N for missing values. Convert to NULL.
-- 4. MovieLens timestamps are Unix seconds. Convert while loading:
--      to_timestamp(ts) AT TIME ZONE 'UTC'
-- 5. MovieLens links.csv gives the IMDb id as a number. Build the key as
--      'tt' || lpad(imdbId::text, 7, '0')
-- 6. MovieLens genres are one pipe-separated string per movie. Split with
--      unnest(string_to_array(genres, '|'))
-- 7. Drop foreign keys or indexes during the big rating load only if it is
--    too slow, and recreate them afterwards. Run ANALYZE when done.


-- ---------------------------------------------------------------------
-- Optional tuning indexes - DO NOT CREATE until the baseline
-- EXPLAIN ANALYZE results are recorded. Candidates come from the
-- analytical queries file.
-- ---------------------------------------------------------------------
-- CREATE INDEX idx_rating_movie        ON rating (movie_id);
-- CREATE INDEX idx_rating_rated_at     ON rating (rated_at);
-- CREATE INDEX idx_movie_release_year  ON movie (release_year);
-- CREATE INDEX idx_movie_genre_genre   ON movie_genre (genre_id, movie_id);
-- CREATE INDEX idx_credit_person       ON credit (person_id);
-- CREATE INDEX idx_credit_category     ON credit (category, person_id);
-- CREATE INDEX idx_person_name         ON person (name);
-- CREATE INDEX idx_tag_movie           ON tag (movie_id);
"""

insert_into_tables = """
    INSERT INTO movie
        SELECT ml.movieID, imdb.tconst, imdb.primarytitle, imdb.startyear, imdb.runtimeminutes, imdb.titletype, imdbRate.averagerating, imdbRate.numvotes
        FROM MovieLensLinks as ml
        INNER JOIN IMDBTitleBasics AS imdb ON imdb.tconst = 'tt' || lpad(ml.imdbId::text, 7, '0')
        INNER JOIN IMDBTitleRatings AS imdbRate ON imdbRate.tconst = imdb.tconst
        GROUP BY ml.movieID, imdb.tconst, imdb.primarytitle, imdb.startyear, imdb.runtimeminutes, imdb.titletype, imdbRate.averagerating, imdbRate.numvotes
        ON CONFLICT DO NOTHING;
        
    INSERT INTO person
        SELECT imdb.nconst, imdb.primaryname, imdb.birthyear, imdb.deathyear
        FROM imdbnamebasicsprofessions as imdb
        WHERE imdb.deathyear IS NULL OR imdb.birthyear IS NULL OR imdb.deathyear >= imdb.birthyear
        ON CONFLICT DO NOTHING;
    INSERT INTO person
        SELECT imdb.nconst, imdb.primaryname, imdb.birthyear, imdb.deathyear
        FROM imdbnamebasicstitles as imdb
        WHERE imdb.deathyear IS NULL OR imdb.birthyear IS NULL OR imdb.deathyear >= imdb.birthyear
        ON CONFLICT DO NOTHING;
        
    INSERT INTO users
        SELECT ml.userid
        FROM movielensratings AS ml
        ON CONFLICT DO NOTHING;
    INSERT INTO users
        SELECT ml.userid
        FROM movielenstags AS ml
        ON CONFLICT DO NOTHING;
        
    INSERT INTO genre (genre_name)
        SELECT ml.genre
        FROM movielensmovies AS ml
        ON CONFLICT DO NOTHING;
        
    INSERT INTO genre (genre_name)
        SELECT imdb.genre
        FROM imdbtitlebasics AS imdb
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
        INNER JOIN movielensmovies AS imdbTB ON imdbTB.movieid = m.movie_id
        INNER JOIN genre AS g ON g.genre_name = imdbTB.genre
        ON CONFLICT DO NOTHING;
        
    INSERT INTO movie_genre
        SELECT m.movie_id, g.genre_id
        FROM movie AS m
        INNER JOIN IMDBtitlebasics AS imdbTB ON imdbTB.tconst = m.imdb_id
        INNER JOIN genre AS g ON g.genre_name = imdbTB.genre
        ON CONFLICT DO NOTHING;    
        
    INSERT INTO credit
        SELECT m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job, ARRAY_AGG(imdbTP."character")
        FROM movie AS m
        INNER JOIN imdbtitleprincipals as imdbTP ON imdbTP.tconst = m.imdb_id
        WHERE imdbTP.nconst IN (SELECT person_id FROM person)
        GROUP BY m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job
        ON CONFLICT DO NOTHING;
        
"""


quickTest = """

    INSERT INTO movie
        SELECT ml.movieID, imdb.tconst, imdb.primarytitle, imdb.startyear, imdb.runtimeminutes, imdb.titletype, imdbRate.averagerating, imdbRate.numvotes
        FROM MovieLensLinks as ml
        INNER JOIN IMDBTitleBasics AS imdb ON imdb.tconst = 'tt' || lpad(ml.imdbId::text, 7, '0')
        INNER JOIN IMDBTitleRatings AS imdbRate ON imdbRate.tconst = imdb.tconst;
        
    INSERT INTO person
        SELECT imdb.nconst, imdb.primaryname, imdb.birthyear, imdb.deathyear
        FROM imdbnamebasicsprofessions as imdb
        WHERE imdb.deathyear IS NULL OR imdb.birthyear IS NULL OR imdb.deathyear >= imdb.birthyear
        ON CONFLICT DO NOTHING;
    INSERT INTO person
        SELECT imdb.nconst, imdb.primaryname, imdb.birthyear, imdb.deathyear
        FROM imdbnamebasicstitles as imdb
        WHERE imdb.deathyear IS NULL OR imdb.birthyear IS NULL OR imdb.deathyear >= imdb.birthyear
        ON CONFLICT DO NOTHING;
        
    INSERT INTO credit
        SELECT m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job, ARRAY_AGG(imdbTP."character")
        FROM movie AS m
        INNER JOIN imdbtitleprincipals as imdbTP ON imdbTP.tconst = m.imdb_id
        WHERE imdbTP.nconst IN (SELECT person_id FROM person)
        GROUP BY m.movie_id, imdbTP.ordering, imdbTP.nconst, imdbTP.category, imdbTP.job
        ON CONFLICT DO NOTHING;
"""

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        conn.autocommit = True
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(table_create)
            cursor.execute(insert_into_tables)
            #cursor.execute(quickTest)
            cursor.execute("select COUNT(*) from credit;")
            rows = cursor.fetchall()
            for row in rows:
                print(row)
except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)