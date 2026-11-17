-- Q3. Users with similar tastes
-- For one target user, find users who rated at least 20 of the same movies
-- and rank them by how close their ratings are (smaller average absolute
-- difference = more similar).
-- Parameter: pass the user id with  -v target_user=1
-- Index ideas: rating(user_id), rating(movie_id, user_id)
WITH target AS (
    SELECT movie_id, rating
    FROM rating
    WHERE user_id = :target_user
)
SELECT r.user_id                                         AS similar_user,
       COUNT(*)                                          AS common_movies,
       ROUND(AVG(ABS(r.rating - t.rating))::numeric, 3)  AS avg_abs_diff
FROM rating r
JOIN target t ON t.movie_id = r.movie_id
WHERE r.user_id <> :target_user
GROUP BY r.user_id
HAVING COUNT(*) >= 20
ORDER BY avg_abs_diff ASC, common_movies DESC
LIMIT 10;
