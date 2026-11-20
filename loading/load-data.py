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
    runtimeMinutes INT NOT NULL,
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
    job VARCHAR(255),
    character VARCHAR(255) NOT NULL,
    PRIMARY KEY (tconst, nconst, character)
);
CREATE TABLE IF NOT EXISTS IMDBTitleRatings (
    tconst VARCHAR(255) NOT NULL,
    averageRating DECIMAL(10, 2) NOT NULL,
    numVotes INT NOT NULL,
    PRIMARY KEY (tconst)
);
"""
#MovieLens Small Set
MovieLensLinksSmall = {"table": "MovieLensLinks", "path": "../data/ml-latest-small/links.csv"}
MovieLensMoviesSmall = {"table": "MovieLensMovies", "path": "../data/ml-latest-small/movies.csv"}
MovieLensRatingsSmall = {"table": "MovieLensRatings", "path": "../data/ml-latest-small/ratings.csv"}
MovieLensTagsSmall = {"table": "MovieLensTags", "path": "../data/ml-latest-small/tags.csv"}

#IMDB Set
IMDBNameBasicsProfessions = {"table": "IMDBNameBasicsProfessions", "path": "../data/imdb/name.basics.tsv"}
IMDBNameBasicsTitles = {"table": "IMDBNameBasicsTitles", "path": "../data/imdb/name.basics.tsv"}
IMDBTitleAKAs = {"table": "IMDBTitleAkas", "path": "../data/imdb/title.akas.tsv"}
IMDBTitleBasics = {"table": "IMDBTitleBasics", "path": "../data/imdb/title.basics.tsv"}
IMDBTitleCrewDirectors = {"table": "IMDBTitleCrewDirectors", "path": "../data/imdb/title.crew.tsv"}
IMDBTitleCrewWriters = {"table": "IMDBTitleCrewWriters", "path": "../data/imdb/title.crew.tsv"}
IMDBTitleEpisode = {"table": "IMDBTitleEpisode", "path": "../data/imdb/title.episode.tsv"}
IMDBTitlePrincipals = {"table": "IMDBTitlePrincipals", "path": "../data/imdb/title.principals.tsv"}
IMDBTitleRatings = {"table": "IMDBTitleRatings", "path": "../data/imdb/title.ratings.tsv"}

def buildInsert(table,values):
    insertRecordStatement = "INSERT INTO " + table + " VALUES ("+ ",".join(values) + ");"
    return insertRecordStatement

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(table_creation)
            #ml small links
            with open(MovieLensLinksSmall["path"], "r", encoding="utf-8") as file:
                myCSV = csv.reader(file)
                next(file)
                for line in myCSV:
                        values = ["NULL" if x.strip() == "" else x for x in line]
                        cursor.execute(buildInsert(MovieLensLinksSmall["table"],values))

            with open(MovieLensMoviesSmall["path"], "r", encoding="utf-8") as file:
                next(file)
                myCSV = csv.reader(file)
                for line in myCSV:
                        values = ["NULL" if x.strip() == "" else x for x in line]
                        if values[2].__contains__("|"):
                            for genre in values[2].strip().split("|"):
                                singleEntry = [values[0],values[1],genre]
                                singleEntry = [x.replace("'","''") for x in singleEntry]
                                singleEntry = ["'"+x.strip()+"'" if not x.isnumeric() else x.strip() for x in singleEntry]
                                cursor.execute(buildInsert(MovieLensMoviesSmall["table"], singleEntry))
                        else:
                            values = [x.replace("'", "''") for x in values]
                            values = ["'" + x.strip() + "'" if not x.isnumeric() else x.strip() for x in values]
                            cursor.execute(buildInsert(MovieLensMoviesSmall["table"], values))

            with open(MovieLensRatingsSmall["path"], "r", encoding="utf-8") as file:
                next(file)
                myCSV = csv.reader(file)
                for line in myCSV:
                    values = ["NULL" if x.strip() == "" else x for x in line]
                    values[3] = "'"+datetime.fromtimestamp(int(values[3]), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")+"'"
                    cursor.execute(buildInsert(MovieLensRatingsSmall["table"], values))

            with open(MovieLensTagsSmall["path"], "r", encoding="utf-8") as file:
                next(file)
                myCSV = csv.reader(file)
                for line in myCSV:
                    values = ["NULL" if x.strip() == "" else x for x in line]
                    values[3] =datetime.fromtimestamp(int(values[3]), tz=timezone.utc).strftime(
                        "%Y-%m-%d %H:%M:%S")
                    values = [x.replace("'", "''") for x in values]
                    values = ["'" + x.strip() + "'" if not x.isnumeric() else x.strip() for x in values]
                    cursor.execute(buildInsert(MovieLensTagsSmall["table"], values))

            with open(IMDBNameBasicsProfessions["path"], "r", encoding="utf-8") as file:
                next(file)
                myCSV = csv.reader(file, delimiter="\t")
                for line in myCSV:
                    values = ["NULL" if x.strip() == "\\N" else x for x in line]
                    values = [values[0], values[1], values[2], values[3], values[4]]
                    values = [x.strip().replace("'", "''").strip("'") for x in values]
                    #print(values)
                    if values[4].__contains__(","):
                        professionList = values[4].split(',')
                        for profession in professionList:
                            values = [values[0], values[1], values[2], values[3], profession]
                            values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__("NULL") else x.strip() for x in values]
                            cursor.execute(buildInsert(IMDBNameBasicsProfessions["table"], values))
                    else:
                        if values[4] == "NULL": values[4] = "unknown"
                        values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x in values]
                        cursor.execute(buildInsert(IMDBNameBasicsProfessions["table"], values))

            with open(IMDBNameBasicsTitles["path"], "r", encoding="utf-8") as file:
                next(file)
                myCSV = csv.reader(file, delimiter="\t")
                for line in myCSV:
                    values = ["NULL" if x.strip() == "\\N" else x for x in line]
                    values = [values[0], values[1], values[2], values[3], values[5]]
                    values = [x.strip().replace("'", "''").strip("'") for x in values]
                    print(values)
                    if values[4].__contains__(","):
                        professionList = values[4].split(',')
                        for profession in professionList:
                            values = [values[0], values[1], values[2], values[3], profession]
                            values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__("NULL") else x.strip() for x in values]
                            cursor.execute(buildInsert(IMDBNameBasicsProfessions["table"], values))
                    else:
                        if values[4] == "NULL": values[4] = "unknown"
                        values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x in values]
                        cursor.execute(buildInsert(IMDBNameBasicsTitles["table"], values))

            cursor.execute("select * from IMDBNameBasicsProfessions")
            rows = cursor.fetchall()
            for row in rows:
                print(row)

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)