-- Q7 (bonus, uses both sources). MovieLens vs IMDb ratings
-- MovieLens uses 0.5 to 5 stars and IMDb uses 1 to 10, so the MovieLens
-- average is doubled before comparing. Shows the movies where the two
-- audiences disagree most (min 1000 MovieLens ratings).
-- Index ideas: rating(movie_id)
WITH ml AS (
    SELECT movie_id,
           AVG(rating) * 2 AS ml_avg_10,
           COUNT(*)        AS ml_num_ratings
    FROM rating
    GROUP BY movie_id
    HAVING COUNT(*) >= 1000
)
SELECT m.title,
       m.release_year,
       ROUND(ml.ml_avg_10::numeric, 2)                              AS movielens_avg_10pt,
       m.imdb_avg_rating,
       ROUND((ml.ml_avg_10 - m.imdb_avg_rating)::numeric, 2)        AS difference
FROM ml
JOIN movie m ON m.movie_id = ml.movie_id
WHERE m.imdb_avg_rating IS NOT NULL
ORDER BY ABS(ml.ml_avg_10 - m.imdb_avg_rating) DESC
LIMIT 20;
