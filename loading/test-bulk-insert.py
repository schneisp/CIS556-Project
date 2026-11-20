from io import StringIO

import psycopg
import csv
from datetime import datetime, timezone
from docutils.writers import null

DB_PARAMETERS = {
    "host": "localhost",
    "port": "5432",
    "dbname": "moviedb",
    "user": "cis556_movies",
    "password": "abc123",
}

temp_tables = """
DROP TABLE IF EXISTS staging_MovieLensRatings, staging_MovieLensTags, staging_MovieLensMovies, staging_MovieLensLinks, staging_IMDBNameBasics, staging_IMDBTitleAkas, staging_IMDBTitleBasics, staging_IMDBTitleCrew, staging_IMDBTitleEpisode, staging_IMDBTitlePrincipals, staging_TitleRatings, staging_MovieLensGenomeTags, staging_MovieLensGenomeScores;
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensRatings (
    raw_UserId INT,
    raw_MovieId INT,
    rating DECIMAL(10, 2),
    timestamp INT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensTags (
    userId INT,
    movieId INT,
    tag TEXT,
    timestamp INT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensMovies (
    movieId INT,
    title TEXT,
    genre TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensLinks (
    movieId INT,
    imdbId INT,
    tmdbId INT
);

CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensGenomeTags (
    tagId,
    tag TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensGenomeScores (
    movieId INT,
    tagId INT,
    relevance float
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBNameBasics (
    nconst VARCHAR(255) NOT NULL,
    primaryName VARCHAR(255) NOT NULL,
    birthYear INT,
    deathYear INT,
    profession VARCHAR(255),
    PRIMARY KEY (nconst, primaryName, profession)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBNameBasics (
    nconst VARCHAR(255) NOT NULL,
    primaryName VARCHAR(255) NOT NULL,
    birthYear INT,
    deathYear INT,
    knownForTitle VARCHAR(255),
    PRIMARY KEY (nconst, primaryName, knownForTitle)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleAkas (
    titleId VARCHAR(255) NOT NULL,
    ordering INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    region VARCHAR(255),
    language VARCHAR(255),
    types VARCHAR(255),
    attributes VARCHAR(255),
    isOriginalTitle BOOLEAN NOT NULL,
    PRIMARY KEY (titleId, ordering)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleBasics (
    tconst VARCHAR(255) NOT NULL,
    titleType VARCHAR(255) NOT NULL,
    primaryTitle VARCHAR(255) NOT NULL,
    originalTitle VARCHAR(255) NOT NULL,
    isAdult BOOLEAN NOT NULL,
    startYear INT,
    endYear INT,
    runtimeMinutes INT,
    genre VARCHAR(255) NOT NULL,
    PRIMARY KEY (tconst, titleType, primaryTitle, genre)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleCrew (
    tconst VARCHAR(255) NOT NULL,
    director VARCHAR(255) NOT NULL,
    PRIMARY KEY (tconst, director)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleEpisode (
    tconst VARCHAR(255) NOT NULL,
    parentTconst VARCHAR(255) NOT NULL,
    seasonNumber INT,
    episodeNumber INT,
    PRIMARY KEY (tconst, parentTconst)
);
CREATE TABLE IF NOT EXISTS IMDBTitlePrincipals (
    tconst VARCHAR(255) NOT NULL,
    ordering INT NOT NULL,
    nconst VARCHAR(255) NOT NULL,
    category VARCHAR(255) NOT NULL,
    job TEXT,
    character TEXT NOT NULL,
    PRIMARY KEY (tconst, ordering, nconst, character)
);
CREATE TABLE IF NOT EXISTS IMDBTitleRatings (
    tconst VARCHAR(255) NOT NULL,
    averageRating DECIMAL(10, 2) NOT NULL,
    numVotes INT NOT NULL,
    PRIMARY KEY (tconst)
);

"""

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        conn.autocommit = True
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(temp_tables)
            bulk_insert = "COPY staging_MovieLensRatings FROM STDIN WITH (FORMAT csv, HEADER true);"
            with open("../data/ml-25m/ratings.csv", "rb") as f:
                with cursor.copy(bulk_insert) as copy:
                    while data := f.read(8192):
                        #print(data)
                        copy.write(data)
            #cursor.copy(bulk_insert)
            cursor.execute("select COUNT(*) from staging_MovieLensRatings")
            rows = cursor.fetchall()
            for row in rows:
                print(row)

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)