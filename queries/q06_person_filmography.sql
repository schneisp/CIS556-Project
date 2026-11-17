-- Q6. Filmography of one person
-- Parameter: pass the name with  -v person_name='Christopher Nolan'
-- Index ideas: person(name), credit(person_id)
SELECT m.release_year,
       m.title,
       c.category,
       c.characters
FROM person p
JOIN credit c ON c.person_id = p.person_id
JOIN movie m  ON m.movie_id  = c.movie_id
WHERE p.name = :'person_name'
ORDER BY m.release_year, m.title;
