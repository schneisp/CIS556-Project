from io import StringIO

import psycopg
import csv
from datetime import datetime, timezone

import os

# Password comes from the environment so it is not committed (README team rules).
DB_PARAMETERS = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": os.environ.get("PGPORT", "5432"),
    "dbname": os.environ.get("PGDATABASE", "moviedb"),
    "user": os.environ.get("PGUSER", "cis556_movies"),
    "password": os.environ.get("PGPASSWORD", ""),
}

temp_tables = """
DROP TABLE IF EXISTS staging_MovieLensRatings, staging_MovieLensTags, staging_MovieLensMovies, 
    staging_MovieLensLinks, staging_IMDBNameBasics, staging_IMDBTitleAkas, 
    staging_IMDBTitleBasics, staging_IMDBTitleCrew, staging_IMDBTitleEpisode, 
    staging_IMDBTitlePrincipals, staging_TitleRatings, 
    staging_MovieLensGenomeTags, staging_MovieLensGenomeScores;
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
    tagId INT,
    tag TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_MovieLensGenomeScores (
    movieId INT,
    tagId INT,
    relevance float
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBNameBasics (
    nconst VARCHAR(255),
    primaryName VARCHAR(255),
    birthYear VARCHAR(255),
    deathYear VARCHAR(255),
    professions TEXT,
    titles TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleAkas (
    titleId VARCHAR(255),
    ordering VARCHAR(255),
    title TEXT,
    region VARCHAR(255),
    language VARCHAR(255),
    types VARCHAR(255),
    attributes VARCHAR(255),
    isOriginalTitle VARCHAR(255)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleBasics (
    tconst VARCHAR(255),
    titleType VARCHAR(255),
    primaryTitle TEXT,
    originalTitle TEXT,
    isAdult BOOLEAN,
    startYear VARCHAR(255),
    endYear VARCHAR(255),
    runtimeMinutes VARCHAR(255),
    genre VARCHAR(255)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleCrew (
    tconst VARCHAR(255),
    directors TEXT,
    writers TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleEpisode (
    tconst VARCHAR(255),
    parentTconst VARCHAR(255),
    seasonNumber VARCHAR(255),
    episodeNumber VARCHAR(255)
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitlePrincipals (
    tconst VARCHAR(255),
    ordering VARCHAR(255),
    nconst VARCHAR(255),
    category VARCHAR(255),
    job TEXT,
    character TEXT
);
CREATE UNLOGGED TABLE IF NOT EXISTS staging_IMDBTitleRatings (
    tconst VARCHAR(255),
    averageRating DECIMAL(10, 2),
    numVotes INT
);

"""

table_creation = """
DROP TABLE IF EXISTS MovieLensTags, MovieLensRatings, MovieLensMovies, MovieLensLinks, IMDBNameBasicsProfessions, IMDBNameBasicsTitles, IMDBTitleAkas, IMDBTitleBasics, IMDBTitleCrewDirectors, IMDBTitleCrewWriters, IMDBTitleEpisode, IMDBTitlePrincipals, IMDBTitleRatings;
CREATE TABLE IF NOT EXISTS MovieLensTags (
    userId INT NOT NULL,
    movieId INT NOT NULL,
    tag TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    PRIMARY KEY (userId, movieId, tag)
);
CREATE TABLE IF NOT EXISTS MovieLensRatings (
    userId INT NOT NULL,
    movieId INT NOT NULL,
    rating DECIMAL NOT NULL,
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
    imdbId INT,
    tmdbId INT,
    PRIMARY KEY (movieId)
);
CREATE TABLE IF NOT EXISTS IMDBNameBasicsProfessions (
    nconst VARCHAR(255) NOT NULL,
    primaryName VARCHAR(255) NOT NULL,
    birthYear INT,
    deathYear INT,
    profession VARCHAR(255),
    PRIMARY KEY (nconst, primaryName, profession)
);
CREATE TABLE IF NOT EXISTS IMDBNameBasicsTitles (
    nconst VARCHAR(255) NOT NULL,
    primaryName VARCHAR(255) NOT NULL,
    birthYear INT,
    deathYear INT,
    knownForTitle VARCHAR(255),
    PRIMARY KEY (nconst, primaryName, knownForTitle)
);
CREATE TABLE IF NOT EXISTS IMDBTitleAkas (
    titleId VARCHAR(255) NOT NULL,
    ordering INT NOT NULL,
    title TEXT NOT NULL,
    region VARCHAR(255),
    language VARCHAR(255),
    types TEXT,
    attributes TEXT,
    isOriginalTitle BOOLEAN NOT NULL,
    PRIMARY KEY (titleId, ordering)
);
CREATE TABLE IF NOT EXISTS IMDBTitleBasics (
    tconst VARCHAR(255) NOT NULL,
    titleType VARCHAR(255) NOT NULL,
    primaryTitle TEXT NOT NULL,
    originalTitle TEXT NOT NULL,
    isAdult BOOLEAN NOT NULL,
    startYear INT,
    endYear INT,
    runtimeMinutes INT,
    genre VARCHAR(255),
    PRIMARY KEY (tconst, titleType, primaryTitle, genre)
);
CREATE TABLE IF NOT EXISTS IMDBTitleCrewDirectors (
    tconst VARCHAR(255) NOT NULL,
    director VARCHAR(255) NOT NULL,
    PRIMARY KEY (tconst, director)
);
CREATE TABLE IF NOT EXISTS IMDBTitleCrewWriters (
    tconst VARCHAR(255) NOT NULL,
    writer VARCHAR(255) NOT NULL,
    PRIMARY KEY (tconst, writer)
);
CREATE TABLE IF NOT EXISTS IMDBTitleEpisode (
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
CREATE TABLE IF NOT EXISTS MovieLensGenomeTags (
    tagId INT NOT NULL,
    tag TEXT,
    PRIMARY KEY (tagId)
);
CREATE TABLE IF NOT EXISTS MovieLensGenomeScores (
    movieId INT NOT NULL,
    tagId INT NOT NULL,
    relevance float,
    PRIMARY KEY (movieId, tagId)
);
"""
MovieLensLinksMappingQuery = """
INSERT INTO MovieLensLinks
    SELECT movieId, imdbId, tmdbId
    FROM staging_MovieLensLinks
    ON CONFLICT (movieId) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensLinks;
"""

MovieLensMoviesMappingQuery = """
INSERT INTO MovieLensMovies
    SELECT movieId, title, string_to_table(genre, '|') as genreSplit
    FROM staging_MovieLensMovies
    ON CONFLICT (movieId, title, genre) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensMovies;
"""

MovieLensRatingsMappingQuery = """
INSERT INTO MovieLensRatings
    SELECT raw_UserId, raw_MovieId, rating, to_timestamp(timestamp)
    FROM staging_MovieLensRatings
    ON CONFLICT (userId, movieId) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensRatings;
"""

MovieLensTagsMappingQuery = """
INSERT INTO MovieLensTags
    SELECT userId, movieId, tag, to_timestamp(timestamp)
    FROM staging_MovieLensTags
    ON CONFLICT (userId, movieId, tag) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensTags;
"""

MovieLensGenomeTagsMappingQuery = """
INSERT INTO MovieLensGenomeTags
    SELECT tagId, tag 
    FROM staging_MovieLensGenomeTags
    ON CONFLICT (tagId) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensGenomeTags;
"""

MovieLensGenomeScoresMappingQuery = """
INSERT INTO MovieLensGenomeScores
    SELECT  movieId, tagId, relevance  
    FROM staging_MovieLensGenomeScores
    ON CONFLICT (movieId, tagId) DO NOTHING;
DROP TABLE IF EXISTS staging_MovieLensGenomeScores;
"""

IMDBNameBasicsProfessionsMappingQuery = """
INSERT INTO IMDBNameBasicsProfessions
    SELECT  nconst, primaryName, 
            CASE WHEN birthYear = '\\N' THEN NULL ELSE CAST(birthYear AS INT) END, 
            CASE WHEN deathYear = '\\N' THEN NULL ELSE CAST(deathYear AS INT) END, 
            string_to_table(professions, ',')   
    FROM staging_IMDBNameBasics
    ON CONFLICT (nconst, primaryName, profession) DO NOTHING;
INSERT INTO IMDBNameBasicsTitles
    SELECT  nconst, primaryName, 
            CASE WHEN birthYear = '\\N' THEN NULL ELSE CAST(birthYear AS INT) END, 
            CASE WHEN deathYear = '\\N' THEN NULL ELSE CAST(deathYear AS INT) END, 
            string_to_table(titles, ',')  
    FROM staging_IMDBNameBasics
    ON CONFLICT (nconst, primaryName, knownForTitle) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBNameBasics;
"""

IMDBTitleCrewDirectorsMappingQuery = """
INSERT INTO IMDBTitleCrewDirectors
    SELECT  tconst, string_to_table(directors,',')
    FROM staging_IMDBTitleCrew
    WHERE directors <> '\\N'
    ON CONFLICT (tconst, director) DO NOTHING;
INSERT INTO IMDBTitleCrewWriters
    SELECT  tconst,string_to_table(writers,',') 
    FROM staging_IMDBTitleCrew
    WHERE writers <> '\\N'
    ON CONFLICT (tconst, writer) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBTitleCrew;
"""

IMDBTitleAKAsMappingQuery = """
INSERT INTO IMDBTitleAKAs
    SELECT  titleId, CAST(ordering AS INT), title,
    CASE WHEN region = '\\N' THEN NULL ELSE region END,
    CASE WHEN language = '\\N' THEN NULL ELSE language END,
    CASE WHEN types = '\\N' THEN NULL ELSE types END,
    CASE WHEN attributes  = '\\N' THEN NULL ELSE attributes END,
    CAST(isOriginalTitle AS BOOLEAN) 
    FROM staging_IMDBTitleAKAs
    ON CONFLICT (titleId, ordering) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBTitleAKAs;
"""

IMDBTitleBasicsMappingQuery = """
INSERT INTO IMDBTitleBasics
    SELECT  tconst, titleType, primaryTitle, originalTitle, CAST(isAdult AS BOOLEAN),
    CASE WHEN startYear = '\\N' THEN NULL ELSE CAST(startYear AS INT) END,
    CASE WHEN endYear = '\\N' THEN NULL ELSE CAST(endYear AS INT) END,
    CASE WHEN runtimeMinutes = '\\N' THEN NULL ELSE CAST(runtimeMinutes AS INT) END,
    trim(unnest(string_to_array(genre, ','))) AS genre
    FROM staging_IMDBTitleBasics
    ON CONFLICT (tconst, titleType, primaryTitle, genre) DO NOTHING;
    
    UPDATE IMDBTitleBasics
    SET genre = '(no genres listed)'
    WHERE genre = '\\N';
DROP TABLE IF EXISTS staging_IMDBTitleBasics;
"""

IMDBTitleEpisodeMappingQuery = """
INSERT INTO IMDBTitleEpisode
    SELECT  tconst, parentTconst,
    CASE WHEN seasonNumber = '\\N' THEN NULL ELSE CAST(seasonNumber AS INT) END,
    CASE WHEN episodeNumber = '\\N' THEN NULL ELSE CAST(episodeNumber AS INT) END
    FROM staging_IMDBTitleEpisode
    ON CONFLICT (tconst, parentTconst) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBTitleEpisode;
"""

# NOTE (Nehasai): IMDb's missing-value marker is the literal two characters \N.
# The checks used to be  x LIKE '%\N%' , but in LIKE a backslash escapes the next
# character, so that pattern matched ANY value containing a capital N
# (characters "Neo", "Nick", "Narrator"; jobs; regions like 'NZ'), and those were
# wrongly turned into NULL / 'N/A'. They are now exact matches:  x = '\N' .
IMDBTitlePrincipalsMappingQuery = """
INSERT INTO IMDBTitlePrincipals
    SELECT  tconst, CAST(ordering AS INT), nconst, category, CASE WHEN job = '\\N' THEN NULL ELSE job END,
    CASE WHEN elem.val = '\\N' THEN category ELSE elem.val END
    FROM staging_IMDBTitlePrincipals
    CROSS JOIN LATERAL jsonb_array_elements_text((CASE WHEN character = '\\N' THEN '["N/A"]' ELSE character END)::jsonb) AS elem(val)
    ON CONFLICT (tconst, ordering, nconst, character) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBTitlePrincipals;
"""

IMDBTitleRatingsMappingQuery = """
INSERT INTO IMDBTitleRatings
    SELECT  tconst, averageRating, numVotes
    FROM staging_IMDBTitleRatings
    ON CONFLICT (tconst) DO NOTHING;
DROP TABLE IF EXISTS staging_IMDBTitleRatings;
"""

#MovieLens Full Set
MovieLensLinks = {"table": "MovieLensLinks", "staging_table": "staging_MovieLensLinks", "path": "../data/ml-25m/links.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensLinksMappingQuery}
MovieLensMovies = {"table": "MovieLensMovies", "staging_table": "staging_MovieLensMovies", "path": "../data/ml-25m/movies.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensMoviesMappingQuery}
MovieLensRatings = {"table": "MovieLensRatings", "staging_table": "staging_MovieLensRatings", "path": "../data/ml-25m/ratings.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensRatingsMappingQuery}
MovieLensTags = {"table": "MovieLensTags", "staging_table": "staging_MovieLensTags", "path": "../data/ml-25m/tags.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensTagsMappingQuery}
MovieLensGenomeTags = {"table": "MovieLensGenomeTags", "staging_table": "staging_MovieLensGenomeTags", "path": "../data/ml-25m/genome-tags.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensGenomeTagsMappingQuery}
MovieLensGenomeScores = {"table": "MovieLensGenomeScores", "staging_table": "staging_MovieLensGenomeScores", "path": "../data/ml-25m/genome-scores.csv", "format": "csv", "delimiter": ",", "mapping": MovieLensGenomeScoresMappingQuery}

#IMDB Set
IMDBNameBasicsProfessions = {"table": "IMDBNameBasicsProfessions", "staging_table": "staging_IMDBNameBasics", "path": "../data/imdb/name.basics.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBNameBasicsProfessionsMappingQuery}
IMDBNameBasicsTitles = {"table": "IMDBNameBasicsTitles", "staging_table": "staging_IMDBNameBasics", "path": "../data/imdb/name.basics.tsv", "format": "csv", "delimiter": "\t", "mapping": ""}
IMDBTitleAKAs = {"table": "IMDBTitleAkas", "staging_table": "staging_IMDBTitleAkas", "path": "../data/imdb/title.akas.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitleAKAsMappingQuery}
IMDBTitleBasics = {"table": "IMDBTitleBasics", "staging_table": "staging_IMDBTitleBasics", "path": "../data/imdb/title.basics.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitleBasicsMappingQuery}
IMDBTitleCrewDirectors = {"table": "IMDBTitleCrewDirectors", "staging_table": "staging_IMDBTitleCrew", "path": "../data/imdb/title.crew.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitleCrewDirectorsMappingQuery}
IMDBTitleCrewWriters = {"table": "IMDBTitleCrewWriters", "staging_table": "staging_IMDBTitleCrew", "path": "../data/imdb/title.crew.tsv", "format": "csv", "delimiter": "\t", "mapping": ""}
IMDBTitleEpisode = {"table": "IMDBTitleEpisode", "staging_table": "staging_IMDBTitleEpisode", "path": "../data/imdb/title.episode.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitleEpisodeMappingQuery}
IMDBTitlePrincipals = {"table": "IMDBTitlePrincipals", "staging_table": "staging_IMDBTitlePrincipals", "path": "../data/imdb/title.principals.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitlePrincipalsMappingQuery}
IMDBTitleRatings = {"table": "IMDBTitleRatings", "staging_table": "staging_IMDBTitleRatings", "path": "../data/imdb/title.ratings.tsv", "format": "csv", "delimiter": "\t", "mapping": IMDBTitleRatingsMappingQuery}

file_list = [MovieLensLinks, MovieLensMovies, MovieLensRatings, MovieLensTags,
             MovieLensGenomeTags, MovieLensGenomeScores,
             IMDBNameBasicsProfessions, IMDBTitleAKAs,
             IMDBTitleBasics, IMDBTitleCrewDirectors,
             IMDBTitleEpisode, IMDBTitlePrincipals, IMDBTitleRatings]

#file_list = [IMDBTitlePrincipals]

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        conn.autocommit = True
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(temp_tables)
            cursor.execute(table_creation)
            for file in file_list:
                escapeChar = ", QUOTE E'\b'" if file["delimiter"] == "\t" else ""
                bulk_insert = "COPY "+file["staging_table"]+" FROM STDIN WITH (FORMAT "+file["format"]+", DELIMITER E'"+file["delimiter"]+"'"+escapeChar+", HEADER true);"
                with open(file["path"], "rb") as f:
                    with cursor.copy(bulk_insert) as copy:
                        while data := f.read(8192):
                            #print(data)
                            copy.write(data)
                #cursor.copy(bulk_insert)
                if file["mapping"] != "" : cursor.execute(file["mapping"])
                cursor.execute("select * from "+file["table"]+" LIMIT 100;")
                #cursor.execute("select genre from " + file["table"] + " GROUP BY genre;")
            rows = cursor.fetchall()
            #print(file["staging_table"])
            for row in rows:
                print(row)
except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)