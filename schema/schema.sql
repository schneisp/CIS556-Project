-- =====================================================================
-- CIS 556 Movie Database (MovieLens + IMDb) - PostgreSQL schema
-- Conceptual design / first draft: Kefa Kioge
-- Logical design, normalization review, final version: Nehasai Kothapally
-- Status: FINAL for loading. Requires PostgreSQL 10 or newer (team: 16).
--
-- This is the BASELINE schema: only primary-key and UNIQUE indexes,
-- which PostgreSQL creates automatically. Tuning indexes live in
-- schema/indexes.sql so the "before" EXPLAIN ANALYZE runs are taken
-- without them. The FD / normalization argument for this design is in
-- the report, section 4.
--
-- Changes from Kefa's draft (all names used by the queries are unchanged):
--   1. credit.characters held a JSON list such as ["Woody","Buzz"], which
--      is not atomic (1NF). Moved to credit_character, one row per
--      character. Only q06 reads it; its updated version is in queries/.
--   2. movie: IMDb average rating and vote count come from the same
--      title.ratings row, so they must be both NULL or both present.
--   3. tag: the PK (user_id, movie_id, tag_text) is kept; duplicate tags in
--      the raw file are dropped by the loader (ON CONFLICT DO NOTHING).
--   4. Loading notes below: lpad() bug fix, and recommendations for the
--      open questions in the ER document.
-- =====================================================================

-- Optional clean rebuild (uncomment to wipe everything and start over)
-- DROP TABLE IF EXISTS credit_character, credit, movie_genre, tag, rating,
--                      genre, person, users, movie CASCADE;


-- ---------------------------------------------------------------------
-- Core entities
-- ---------------------------------------------------------------------

CREATE TABLE movie (
    movie_id         INTEGER      PRIMARY KEY,               -- MovieLens movie id
    imdb_id          TEXT         NOT NULL UNIQUE,           -- e.g. tt0114709; second candidate key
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
    CONSTRAINT movie_imdb_votes_pos  CHECK (imdb_num_votes IS NULL OR imdb_num_votes >= 0),
    CONSTRAINT movie_imdb_pair       CHECK ((imdb_avg_rating IS NULL) = (imdb_num_votes IS NULL))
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
    rated_at  TIMESTAMP    NOT NULL,                         -- UTC
    PRIMARY KEY (user_id, movie_id),
    CONSTRAINT rating_value_chk CHECK (rating BETWEEN 0.5 AND 5.0 AND rating * 2 = TRUNC(rating * 2))
);

CREATE TABLE tag (
    user_id    INTEGER    NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    movie_id   INTEGER    NOT NULL REFERENCES movie (movie_id) ON DELETE CASCADE,
    tag_text   TEXT       NOT NULL,
    tagged_at  TIMESTAMP  NOT NULL,                          -- UTC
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
    PRIMARY KEY (movie_id, ordering),
    CONSTRAINT credit_ordering_pos CHECK (ordering > 0)
);

-- One row per character played in a credit (from the JSON list in
-- title.principals.characters). Weak entity of CREDIT.
CREATE TABLE credit_character (
    movie_id        INTEGER  NOT NULL,
    ordering        INTEGER  NOT NULL,
    character_name  TEXT     NOT NULL,
    PRIMARY KEY (movie_id, ordering, character_name),
    FOREIGN KEY (movie_id, ordering) REFERENCES credit (movie_id, ordering) ON DELETE CASCADE
);


-- ---------------------------------------------------------------------
-- Loading notes (for Spencer)
-- ---------------------------------------------------------------------
-- 1. Load parents before children, in this order:
--      users, genre, movie, person, movie_genre, rating, tag, credit, credit_character
-- 2. Load raw files into staging tables first, then INSERT ... SELECT into
--    these tables after cleaning. Do not COPY raw files straight in.
-- 3. IMDb files use \N for missing values. Convert to NULL. IMDb TSVs are
--    not quoted, so read them with: FORMAT csv, DELIMITER E'\t', QUOTE E'\b', NULL '\N'.
-- 4. MovieLens timestamps are Unix seconds. Convert while loading:
--      to_timestamp(ts) AT TIME ZONE 'UTC'
-- 5. MovieLens links.csv gives the IMDb id as a number. Build the key as
--      'tt' || CASE WHEN length(imdbId) < 7 THEN lpad(imdbId, 7, '0') ELSE imdbId END
--    (plain lpad(x, 7, '0') CUTS 8-digit ids such as tt10000000 down to 7 characters).
-- 6. Genres (open question in the ER doc): recommended to use MovieLens
--    only, the source the ratings belong to. IMDb uses a different list
--    (Music vs Musical, Family vs Children, Biography, ...), and loading both
--    puts near-duplicate genres into Q01. Split with
--    unnest(string_to_array(genres, '|')) and skip '(no genres listed)'.
-- 7. Movies with no IMDb match are dropped (Requirements, assumption 1).
--    Only people with a credit on a kept movie are loaded (assumption 2).
-- 8. credit comes from title.principals only. Its 'director' rows are what
--    q02 counts. title.crew is not loaded (decision recorded in section 4).
-- 9. credit_character: for each principals row whose characters is not NULL,
--      jsonb_array_elements_text(characters::jsonb)  -> one row each (use DISTINCT).
-- 10. tag: keep one row per (user_id, movie_id, tag_text).
-- 11. Run VACUUM ANALYZE when the load is finished.
