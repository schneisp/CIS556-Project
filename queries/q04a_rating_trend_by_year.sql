-- Q4a. Rating trends by the year the rating was given
-- Index ideas: rating(rated_at)
SELECT EXTRACT(YEAR FROM rated_at)::int      AS rating_year,
       COUNT(*)                              AS num_ratings,
       ROUND(AVG(rating)::numeric, 3)        AS avg_rating
FROM rating
GROUP BY 1
ORDER BY 1;
