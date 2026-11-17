-- Q5. Full details for one movie
-- Genres, MovieLens rating stats, IMDb rating, and the top billed cast.
-- Parameter: pass the movie id with  -v movie_id=1
-- Index ideas: movie_genre(movie_id), rating(movie_id), credit(movie_id, ordering)
SELECT m.title,
       m.release_year,
       m.runtime_minutes,
       (SELECT STRING_AGG(g.genre_name, ', ' ORDER BY g.genre_name)
        FROM movie_genre mg
        JOIN genre g ON g.genre_id = mg.genre_id
        WHERE mg.movie_id = m.movie_id)                        AS genres,
       (SELECT ROUND(AVG(r.rating)::numeric, 2)
        FROM rating r WHERE r.movie_id = m.movie_id)           AS movielens_avg_rating,
       (SELECT COUNT(*)
        FROM rating r WHERE r.movie_id = m.movie_id)           AS movielens_num_ratings,
       m.imdb_avg_rating,
       m.imdb_num_votes,
       (SELECT STRING_AGG(p.name, ', ' ORDER BY c.ordering)
        FROM credit c
        JOIN person p ON p.person_id = c.person_id
        WHERE c.movie_id = m.movie_id
          AND c.category IN ('actor', 'actress')
          AND c.ordering <= 10)                                AS top_billed_cast
FROM movie m
WHERE m.movie_id = :movie_id;
