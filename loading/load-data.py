import psycopg

DB_PARAMETERS = {
    "host": "localhost",
    "port": "5432",
    "dbname": "moviedb",
    "user": "cis556_movies",
    "password": "abc123",
}

try:
    with psycopg.connect(**DB_PARAMETERS) as conn:
        with conn.cursor() as cursor:
            print("Connected to database")

except psycopg.Error as e:
    print("Error while connecting to PostgreSQL", e)