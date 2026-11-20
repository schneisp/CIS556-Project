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
#MovieLens Small Set
MovieLensLinksSmall = {"table": "MovieLensLinks", "path": "../data/ml-latest-small/links.csv"}
MovieLensMoviesSmall = {"table": "MovieLensMovies", "path": "../data/ml-latest-small/movies.csv"}
MovieLensRatingsSmall = {"table": "MovieLensRatings", "path": "../data/ml-latest-small/ratings.csv"}
MovieLensTagsSmall = {"table": "MovieLensTags", "path": "../data/ml-latest-small/tags.csv"}

#MovieLens Full Set
MovieLensLinks = {"table": "MovieLensLinks", "path": "../data/ml-25m/links.csv"}
MovieLensMovies = {"table": "MovieLensMovies", "path": "../data/ml-25m/movies.csv"}
MovieLensRatings = {"table": "MovieLensRatings", "path": "../data/ml-25m/ratings.csv"}
MovieLensTags = {"table": "MovieLensTags", "path": "../data/ml-25m/tags.csv"}
MovieLensGenomeTags = {"table": "MovieLensGenomeTags", "path": "../data/ml-25m/genome-tags.csv"}
MovieLensGenomeScores = {"table": "MovieLensGenomeScores", "path": "../data/ml-25m/genome-scores.csv"}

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
    insertRecordStatement = "INSERT INTO " + table + " VALUES ("+ ",".join(values) + ") ON CONFLICT DO NOTHING;"
    return insertRecordStatement

def MovieLensLinksInsert(cursor, MovieLensLinks):
    print("MovieLensLinks inserting")
    with open(MovieLensLinks["path"], "r", encoding="utf-8") as file:
        myCSV = csv.reader(file)
        next(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            cursor.execute(buildInsert(MovieLensLinks["table"], values))
    print("MovieLens Links Inserted")

def MovieLensMoviesInsert(cursor, MovieLensMovies):
    print("MovieLensMovies inserting")
    with open(MovieLensMovies["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            if values[2].__contains__("|"):
                for genre in values[2].strip().split("|"):
                    singleEntry = [values[0], values[1], genre]
                    singleEntry = [x.replace("'", "''") for x in singleEntry]
                    singleEntry = ["'" + x.strip() + "'" if not x.isnumeric() else x.strip() for x in singleEntry]
                    cursor.execute(buildInsert(MovieLensMovies["table"], singleEntry))
            else:
                values = [x.replace("'", "''") for x in values]
                values = ["'" + x.strip() + "'" if not x.isnumeric() else x.strip() for x in values]
                cursor.execute(buildInsert(MovieLensMovies["table"], values))
    print("MovieLens Movies Inserted")

def MovieLensRatingsInsert(cursor, MovieLensRatings):
    print("MovieLensRatings inserting")
    with open(MovieLensRatings["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            values[3] = "'" + datetime.fromtimestamp(int(values[3]), tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S") + "'"
            cursor.execute(buildInsert(MovieLensRatings["table"], values))
    print("MovieLens Ratings Inserted")

def MovieLensTagsInsert(cursor, MovieLensTags):
    print("MovieLensTags inserting")
    with open(MovieLensTags["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            values[3] = datetime.fromtimestamp(int(values[3]), tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S")
            values = [x.replace("'", "''") for x in values]
            values = ["'" + x.strip() + "'" if not x.isnumeric() else x.strip() for x in values]
            cursor.execute(buildInsert(MovieLensTags["table"], values))
    print("MovieLens Tags Inserted")

def IMDBNameBasicsProfessionsInsert(cursor, IMDBNameBasicsProfessions):
    print("IMDBNameBasicsProfessions inserting")
    with open(IMDBNameBasicsProfessions["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [values[0], values[1], values[2], values[3], values[4]]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[4].__contains__(","):
                professionList = values[4].split(',')
                for profession in professionList:
                    values = [values[0], values[1], values[2], values[3], profession]
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    cursor.execute(buildInsert(IMDBNameBasicsProfessions["table"], values))
            else:
                if values[4] == "NULL": values[4] = "unknown"
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                cursor.execute(buildInsert(IMDBNameBasicsProfessions["table"], values))
    print("IMDBNameBasicsProfessions Inserted")

def IMDBBasicsTitleInsert(cursor, IMDBNameBasicsTitles):
    print("IMDBNameBasicsTitles inserting")
    with open(IMDBNameBasicsTitles["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [values[0], values[1], values[2], values[3], values[5]]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[4].__contains__(","):
                professionList = values[4].split(',')
                for profession in professionList:
                    values = [values[0], values[1], values[2], values[3], profession]
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    cursor.execute(buildInsert(IMDBNameBasicsTitles["table"], values))
            else:
                if values[4] == "NULL": values[4] = "unknown"
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                cursor.execute(buildInsert(IMDBNameBasicsTitles["table"], values))
    print("IMDBNameBasicsTitles Inserted")

def IMDBTitleAKAsInsert(cursor, IMDBTitleAKAs):
    print("IMDBTitleAKAs inserting")
    with open(IMDBTitleAKAs["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                      in values]
            values[7] = "TRUE" if values[7] else "FALSE"
            values[1] = "'" + values[1].strip("'") + "'"
            cursor.execute(buildInsert(IMDBTitleAKAs["table"], values))
    print("IMDBTitleAKAs Inserted")

def IMDBTitleBasicsInsert(cursor, IMDBTitleBasics):
    print("IMDBTitleBasics inserting")
    with open(IMDBTitleBasics["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[8].__contains__(","):
                professionList = values[8].split(',')
                for profession in professionList:
                    values = [values[0], values[1], values[2], values[3],  values[4], values[5], values[6], values[7], profession]
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    values[4] = "TRUE" if values[4] == 1 or values[4].__contains__("t") else "FALSE"
                    #print(values)
                    cursor.execute(buildInsert(IMDBTitleBasics["table"], values))
            else:
                if values[8] == "NULL": values[8] = "N/A"
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                values[4] = "TRUE" if values[4] == 1 or values[4].__contains__("t") else "FALSE"
                #print(values)
                cursor.execute(buildInsert(IMDBTitleBasics["table"], values))
    print("IMDBTitleBasics Inserted")

def IMDBTitleCrewDirectorsInsert(cursor, IMDBTitleCrewDirectors):
    print("IMDBTitleCrewDirectors inserting")
    with open(IMDBTitleCrewDirectors["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            line = [line[0], line[1]]
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[1].__contains__(","):
                professionList = values[1].split(',')
                for profession in professionList:
                    values = [values[0], profession]
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    #print(values)
                    cursor.execute(buildInsert(IMDBTitleCrewDirectors["table"], values))
            else:
                if values[1] == "NULL": continue
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                #print(values)
                cursor.execute(buildInsert(IMDBTitleCrewDirectors["table"], values))
    print("IMDBTitleCrewDirectors Inserted")

def IMDBTitleCrewWritersInsert(cursor, IMDBTitleCrewWriters):
    print("IMDBTitleCrewWriters inserting")
    with open(IMDBTitleCrewWriters["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            line = [line[0], line[1]]
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[1].__contains__(","):
                professionList = values[1].split(',')
                for profession in professionList:
                    values = [values[0], profession]
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    #print(values)
                    cursor.execute(buildInsert(IMDBTitleCrewWriters["table"], values))
            else:
                if values[1] == "NULL": continue
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                #print(values)
                cursor.execute(buildInsert(IMDBTitleCrewWriters["table"], values))
    print("IMDBTitleCrewWriters Inserted")

def IMDBTitleEpisodeInsert(cursor, IMDBTitleEpisode):
    print("IMDBTitleEpisode inserting")
    with open(IMDBTitleEpisode["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                      in values]
            #print(values)
            cursor.execute(buildInsert(IMDBTitleEpisode["table"], values))
    print("IMDBTitleEpisode Inserted")

def IMDBTitlePrincipalsInsert(cursor, IMDBTitlePrincipals):
    print("IMDBTitlePrincipals inserting")
    with open(IMDBTitlePrincipals["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            if values[5].__contains__(","):
                professionList = values[5].split(',')
                for profession in professionList:
                    values = [values[0], values[1], values[2], values[3], values[4], profession.strip("[").strip("]").strip("\"")]
                    if values[5] == "NULL": values[5] = "N/A"
                    values = [
                        "'" + x.strip() + "'" if not x.isnumeric() and not x.startswith("'") and not x.__contains__(
                            "NULL") else x.strip() for x in values]
                    values[5] = "'" + values[5].strip("'") + "'"
                    #print(values)
                    cursor.execute(buildInsert(IMDBTitlePrincipals["table"], values))
            else:
                values[5] = values[5].strip("[").strip("]").strip("\"")
                if values[5] == "NULL": values[5] = "N/A"
                values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                          in values]
                values[5] = "'"+values[5].strip("'")+"'"
                #print(values)
                cursor.execute(buildInsert(IMDBTitlePrincipals["table"], values))
    print("IMDBTitlePrincipals Inserted")

def IMDBTitleRatingsInsert(cursor, IMDBTitleRatings):
    print("IMDBTitleRatings inserting")
    with open(IMDBTitleRatings["path"], "r", encoding="utf-8") as file:
        next(file)
        myCSV = csv.reader(file, delimiter="\t")
        for line in myCSV:
            values = ["NULL" if x.strip() == "\\N" else x for x in line]
            values = ["'" + x.strip() + "'" if not x.isnumeric() and not x.__contains__("NULL") else x.strip() for x
                      in values]
            #print(values)
            cursor.execute(buildInsert(IMDBTitleRatings["table"], values))
    print("IMDBTitleRatings Inserted")

def MovieLensGenomeTagsInsert(cursor, MovieLensGenomeTags):
    print("MovieLensGenomeTags inserting")
    with open(MovieLensGenomeTags["path"], "r", encoding="utf-8") as file:
        myCSV = csv.reader(file)
        next(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            values = [x.strip().replace("'", "''").strip("'") for x in values]
            values[1] = "'" + values[1] + "'"
            #print(values)
            cursor.execute(buildInsert(MovieLensGenomeTags["table"], values))
    print("MovieLensGenomeTags Inserted")

def MovieLensGenomeScoresInsert(cursor, MovieLensGenomeScores):
    print("MovieLensGenomeScores inserting")
    with open(MovieLensGenomeScores["path"], "r", encoding="utf-8") as file:
        myCSV = csv.reader(file)
        next(file)
        for line in myCSV:
            values = ["NULL" if x.strip() == "" else x for x in line]
            print(values)
            cursor.execute(buildInsert(MovieLensGenomeScores["table"], values))
    print("MovieLensGenomeScores Inserted")

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        conn.autocommit = True
        with conn.cursor() as cursor:
            print("Connected to database")
            cursor.execute(table_creation)

            #ml small links
#            MovieLensLinksInsert(cursor, MovieLensLinksSmall)
#            MovieLensMoviesInsert(cursor, MovieLensMoviesSmall)
#            MovieLensRatingsInsert(cursor, MovieLensRatingsSmall)
#            MovieLensTagsInsert(cursor, MovieLensTagsSmall)

            #Insert MovieLens Dataset
            MovieLensLinksInsert(cursor, MovieLensLinks)
            MovieLensMoviesInsert(cursor, MovieLensMovies)
            MovieLensRatingsInsert(cursor, MovieLensRatings)
            MovieLensTagsInsert(cursor, MovieLensTags)
            MovieLensGenomeTagsInsert(cursor, MovieLensGenomeTags)
            MovieLensGenomeTagsInsert(cursor, MovieLensGenomeTags)

            #Insert IMDB Dataset
            IMDBNameBasicsProfessionsInsert(cursor, IMDBNameBasicsProfessions)
            IMDBBasicsTitleInsert(cursor, IMDBNameBasicsTitles)
            IMDBTitleAKAsInsert(cursor, IMDBTitleAKAs)
            IMDBTitleBasicsInsert(cursor, IMDBTitleBasics)
            IMDBTitleCrewDirectorsInsert(cursor, IMDBTitleCrewDirectors)
            IMDBTitleCrewWritersInsert(cursor, IMDBTitleCrewWriters)
            IMDBTitleEpisodeInsert(cursor, IMDBTitleEpisode)
            IMDBTitlePrincipalsInsert(cursor, IMDBTitlePrincipals)
            IMDBTitleRatingsInsert(cursor, IMDBTitleRatings)


            cursor.execute("select * from IMDBNameBasicsProfessions")
            rows = cursor.fetchall()
            for row in rows:
                print(row)

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)