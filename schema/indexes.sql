-- =====================================================================
-- CIS 556 Movie Database - tuning indexes ("after" state)
-- Author: Nehasai Kothapally
--
-- Run ONLY after the baseline ("before") EXPLAIN ANALYZE results are
-- saved in results/before/. schema/drop_indexes.sql undoes this file, so
-- the experiment can be repeated. experiments/run_explain.py does the
-- whole before -> indexes -> after cycle automatically.
--
-- What the baseline already has (created by PRIMARY KEY / UNIQUE):
--   rating(user_id, movie_id)   credit(movie_id, ordering)
--   movie_genre(movie_id, genre_id)   tag(user_id, movie_id, tag_text)
--   movie(movie_id), movie(imdb_id), person(person_id), genre(genre_name)
-- PostgreSQL does NOT index foreign-key columns by itself, so any lookup
-- that goes in the "other direction" of a link table (rating by movie,
-- credit by person) is a full table scan until these indexes exist.
-- =====================================================================

-- Q05, Q03 (and available to Q01/Q04b/Q07): rating rows of one movie.
-- The PK starts with user_id, so it cannot find a movie's ratings.
-- INCLUDE (user_id, rating) makes the index COVERING: Q03 and Q05 need
-- only these columns, so they run as index-only scans and never visit the
-- 25M-row table, whose rows are stored in user order (one movie's
-- ratings are spread over the whole table).
CREATE INDEX IF NOT EXISTS idx_rating_movie    ON rating (movie_id) INCLUDE (user_id, rating);

-- Q06: all credits of one person (PK starts with movie_id).
CREATE INDEX IF NOT EXISTS idx_credit_person   ON credit (person_id);

-- Q02: only the 'director' credits, grouped by person. Equality on the
-- first column, then person_id in order; INCLUDE (movie_id) lets the
-- COUNT(DISTINCT movie_id) be answered from the index alone.
CREATE INDEX IF NOT EXISTS idx_credit_category ON credit (category, person_id) INCLUDE (movie_id);

-- Q06: find the person by exact name (WHERE p.name = :'person_name').
CREATE INDEX IF NOT EXISTS idx_person_name     ON person (name);

-- New indexes need fresh statistics, and VACUUM sets the visibility map
-- that index-only scans depend on.
VACUUM ANALYZE;


-- ---------------------------------------------------------------------
-- Evaluated and NOT created (tested; the planner never used them)
-- ---------------------------------------------------------------------
-- rating(rated_at)         Q04a groups EVERY rating by year. An index can only
--                          help when a WHERE clause selects a small part of the
--                          table; reading all 25M rows through it would be slower
--                          than one sequential scan.
-- movie(release_year)      Q04b likewise aggregates all ratings; the filter
--                          release_year IS NOT NULL keeps almost every movie.
-- movie_genre(genre_id,    Q01 ranks every genre, so it needs every row of
--             movie_id)    movie_genre (a ~150k-row table, cheap to scan).
-- tag(movie_id)            no query filters tags by movie.
-- Each unused index would still cost disk space and slow every INSERT/UPDATE.
--
-- Index sizes, for the report:
--   SELECT indexrelname, pg_size_pretty(pg_relation_size(indexrelid)), idx_scan
--   FROM pg_stat_user_indexes WHERE indexrelname LIKE 'idx_%';
