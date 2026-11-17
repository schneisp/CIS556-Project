-- Q2. Most active directors
-- Directors ranked by number of movies directed, with the average IMDb
-- rating of those movies.
-- Index ideas: credit(category, person_id), credit(movie_id)
SELECT p.person_id,
       p.name,
       COUNT(DISTINCT c.movie_id)                   AS movies_directed,
       ROUND(AVG(m.imdb_avg_rating)::numeric, 2)    AS avg_imdb_rating
FROM credit c
JOIN person p ON p.person_id = c.person_id
JOIN movie m  ON m.movie_id  = c.movie_id
WHERE c.category = 'director'
GROUP BY p.person_id, p.name
ORDER BY movies_directed DESC, avg_imdb_rating DESC NULLS LAST
LIMIT 20;
