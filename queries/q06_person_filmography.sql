-- Q6. Filmography of one person
-- Parameter: pass the name with  -v person_name='Christopher Nolan'
-- Index ideas: person(name), credit(person_id)
-- (Updated by Nehasai: characters now come from credit_character,
--  one row per character, joined back into a comma list.)
SELECT m.release_year,
       m.title,
       c.category,
       (SELECT STRING_AGG(cc.character_name, ', ' ORDER BY cc.character_name)
        FROM credit_character cc
        WHERE cc.movie_id = c.movie_id
          AND cc.ordering = c.ordering)         AS characters
FROM person p
JOIN credit c ON c.person_id = p.person_id
JOIN movie m  ON m.movie_id  = c.movie_id
WHERE p.name = :'person_name'
ORDER BY m.release_year, m.title;
