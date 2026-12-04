-- Return to the baseline ("before") state: only PRIMARY KEY / UNIQUE indexes.
-- Undoes schema/indexes.sql so the before/after experiment can be repeated.
DROP INDEX IF EXISTS idx_rating_movie, idx_credit_person, idx_credit_category, idx_person_name;
VACUUM ANALYZE;
