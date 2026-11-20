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
    tag VARCHAR(255) NOT NULL,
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
    title VARCHAR(255) NOT NULL,
    region VARCHAR(255),
    language VARCHAR(255),
    types VARCHAR(255),
    attributes VARCHAR(255),
    isOriginalTitle BOOLEAN NOT NULL,
    PRIMARY KEY (titleId, ordering)
);
CREATE TABLE IF NOT EXISTS IMDBTitleBasics (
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

#MovieLens Full Set
MovieLensLinks = {"table": "MovieLensLinks", "staging_table": "staging_MovieLensLinks", "path": "../data/ml-25m/links.csv", "format": "csv", "delimiter": ","}
MovieLensMovies = {"table": "MovieLensMovies", "staging_table": "staging_MovieLensMovies", "path": "../data/ml-25m/movies.csv", "format": "csv", "delimiter": ","}
MovieLensRatings = {"table": "MovieLensRatings", "staging_table": "staging_MovieLensRatings", "path": "../data/ml-25m/ratings.csv", "format": "csv", "delimiter": ","}
MovieLensTags = {"table": "MovieLensTags", "staging_table": "staging_MovieLensTags", "path": "../data/ml-25m/tags.csv", "format": "csv", "delimiter": ","}
MovieLensGenomeTags = {"table": "MovieLensGenomeTags", "staging_table": "staging_MovieLensGenomeTags", "path": "../data/ml-25m/genome-tags.csv", "format": "csv", "delimiter": ","}
MovieLensGenomeScores = {"table": "MovieLensGenomeScores", "staging_table": "staging_MovieLensGenomeScores", "path": "../data/ml-25m/genome-scores.csv", "format": "csv", "delimiter": ","}

#IMDB Set
IMDBNameBasicsProfessions = {"table": "IMDBNameBasicsProfessions", "staging_table": "staging_IMDBNameBasics", "path": "../data/imdb/name.basics.tsv", "format": "csv", "delimiter": "\t"}
IMDBNameBasicsTitles = {"table": "IMDBNameBasicsTitles", "staging_table": "staging_IMDBNameBasics", "path": "../data/imdb/name.basics.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleAKAs = {"table": "IMDBTitleAkas", "staging_table": "staging_IMDBTitleAkas", "path": "../data/imdb/title.akas.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleBasics = {"table": "IMDBTitleBasics", "staging_table": "staging_IMDBTitleBasics", "path": "../data/imdb/title.basics.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleCrewDirectors = {"table": "IMDBTitleCrewDirectors", "staging_table": "staging_IMDBTitleCrew", "path": "../data/imdb/title.crew.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleCrewWriters = {"table": "IMDBTitleCrewWriters", "staging_table": "staging_IMDBTitleCrew", "path": "../data/imdb/title.crew.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleEpisode = {"table": "IMDBTitleEpisode", "staging_table": "staging_IMDBTitleEpisode", "path": "../data/imdb/title.episode.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitlePrincipals = {"table": "IMDBTitlePrincipals", "staging_table": "staging_IMDBTitlePrincipals", "path": "../data/imdb/title.principals.tsv", "format": "csv", "delimiter": "\t"}
IMDBTitleRatings = {"table": "IMDBTitleRatings", "staging_table": "staging_IMDBTitleRatings", "path": "../data/imdb/title.ratings.tsv", "format": "csv", "delimiter": "\t"}

file_list = [MovieLensLinks, MovieLensMovies, MovieLensRatings, MovieLensTags,
             MovieLensGenomeTags, MovieLensGenomeScores,
             IMDBNameBasicsProfessions, IMDBTitleAKAs,
             IMDBTitleBasics, IMDBTitleCrewDirectors,
             IMDBTitleEpisode, IMDBTitlePrincipals, IMDBTitleRatings]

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
                cursor.execute("select COUNT(*) from "+file["staging_table"]+";")
                rows = cursor.fetchall()
                print(file["staging_table"])
                for row in rows:
                    print(row)

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)