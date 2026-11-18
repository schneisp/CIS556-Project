import psycopg

DB_PARAMETERS = {
    "host": "localhost",
    "port": "5432",
    "dbname": "moviedb",
    "user": "cis556_movies",
    "password": "abc123",
}

table_creation = """
DROP TABLE MovieLensTags, MovieLensRatings, MovieLensMovies, MovieLensLinks;
CREATE TABLE IF NOT EXISTS MovieLensTags (
    userId INT NOT NULL,
    movieId INT NOT NULL,
    tag VARCHAR(255) NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    PRIMARY KEY (userId, movieId, tag)
);
CREATE TABLE IF NOT EXISTS MovieLensRatings (
    userId INT NOT NULL,
    movieId INT NOT NULL,
    rating INT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    PRIMARY KEY (userId, movieId)
);
CREATE TABLE IF NOT EXISTS MovieLensMovies (
    movieId INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    genre VARCHAR(255) NOT NULL,
    PRIMARY KEY (movieId, title, genre)
);
CREATE TABLE IF NOT EXISTS MovieLensLinks (
    movieId INT NOT NULL,
    imdbId INT NOT NULL,
    tmdbId INT NOT NULL,
    PRIMARY KEY (movieId)
)
"""

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(table_creation)

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)