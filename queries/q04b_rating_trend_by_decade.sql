-- Q4b. Rating trends by movie release decade
-- Index ideas: movie(release_year), rating(movie_id)
SELECT (m.release_year / 10) * 10            AS release_decade,
       COUNT(*)                              AS num_ratings,
       ROUND(AVG(r.rating)::numeric, 3)      AS avg_rating
FROM rating r
JOIN movie m ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY 1
ORDER BY 1;
