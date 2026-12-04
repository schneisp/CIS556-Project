-- Q1. Top-rated movies per genre
-- Top 10 per genre by average MovieLens rating, only movies with at least
-- 100 ratings so a single 5-star vote cannot win.
-- Index ideas: rating(movie_id), movie_genre(genre_id, movie_id)
WITH movie_stats AS (
    SELECT movie_id,
           AVG(rating) AS avg_rating,
           COUNT(*)    AS num_ratings
    FROM rating
    GROUP BY movie_id
    HAVING COUNT(*) >= 100
),
ranked AS (
    SELECT g.genre_name,
           m.title,
           m.release_year,
           s.avg_rating,
           s.num_ratings,
           ROW_NUMBER() OVER (
               PARTITION BY g.genre_id
               ORDER BY s.avg_rating DESC, s.num_ratings DESC
           ) AS rn
    FROM movie_stats s
    JOIN movie m        ON m.movie_id  = s.movie_id
    JOIN movie_genre mg ON mg.movie_id = m.movie_id
    JOIN genre g        ON g.genre_id  = mg.genre_id
    WHERE g.genre_name <> '(no genres listed)'
)
SELECT genre_name,
       rn AS rank_in_genre,
       title,
       release_year,
       ROUND(avg_rating::numeric, 2) AS avg_rating,
       num_ratings
FROM ranked
WHERE rn <= 10
ORDER BY genre_name, rn;
