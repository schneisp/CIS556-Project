#!/usr/bin/env python3
"""Generate small fake MovieLens + IMDb files in the real file formats.

Only for testing the schema / transform / experiment scripts without the
real downloads. Not for the report timings.

    python3 tools/make_synthetic_data.py out_dir [--ratings 2000000]
"""
import argparse, csv, json, os, random

GENRES = ["Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
          "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "IMAX",
          "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western"]
PROFS = ["actor", "actress", "director", "writer", "producer", "composer",
         "cinematographer", "editor"]
CATS = ["actor", "actress", "director", "writer", "producer", "composer"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--movies", type=int, default=20000)
    ap.add_argument("--users", type=int, default=60000)
    ap.add_argument("--ratings", type=int, default=2000000)
    ap.add_argument("--people", type=int, default=120000)
    a = ap.parse_args()
    rnd = random.Random(556)
    ml, imdb = os.path.join(a.out, "movielens"), os.path.join(a.out, "imdb")
    os.makedirs(ml, exist_ok=True); os.makedirs(imdb, exist_ok=True)

    movie_ids = sorted(rnd.sample(range(1, a.movies * 10), a.movies))
    imdb_of = {m: 100000 + i * 7 for i, m in enumerate(movie_ids)}
    imdb_of[movie_ids[-1]] = 12345678          # one 8-digit tconst
    years = {m: rnd.randint(1920, 2019) for m in movie_ids}

    with open(f"{ml}/movies.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["movieId", "title", "genres"])
        for i, m in enumerate(movie_ids):
            gs = "|".join(rnd.sample(GENRES, rnd.randint(1, 3))) if i % 50 else "(no genres listed)"
            title = f"Movie, The {m}" if i % 9 == 0 else f"Movie {m}"
            w.writerow([m, f"{title} ({years[m]})" if i % 97 else title, gs])
    with open(f"{ml}/links.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["movieId", "imdbId", "tmdbId"])
        for m in movie_ids:
            w.writerow([m, f"{imdb_of[m]:07d}", m + 5])

    # ratings: popularity is skewed (a few movies get most ratings), per user unique
    weights = [1.0 / (r + 1) ** 0.9 for r in range(len(movie_ids))]
    pop = movie_ids[:]; rnd.shuffle(pop)
    cum, t = [], 0.0
    for x in weights:
        t += x; cum.append(t)
    per_user = max(1, a.ratings // a.users)
    n = 0
    with open(f"{ml}/ratings.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["userId", "movieId", "rating", "timestamp"])
        for u in range(1, a.users + 1):
            k = max(1, int(rnd.expovariate(1 / per_user)))
            seen = set(rnd.choices(pop, cum_weights=cum, k=k))
            for m in seen:
                ts = rnd.randint(824000000, 1574000000)
                w.writerow([u, m, rnd.choice([0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]), ts])
                n += 1
    with open(f"{ml}/tags.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["userId", "movieId", "tag", "timestamp"])
        for _ in range(a.ratings // 25):
            w.writerow([rnd.randint(1, a.users + 50), rnd.choice(movie_ids),
                        rnd.choice(["funny", "dark", "classic", "twist ending", "based on a book", " "]),
                        rnd.randint(1100000000, 1574000000)])

    def nv(x): return "\\N" if x is None else str(x)
    tsv = lambda p: open(p, "w")
    with tsv(f"{imdb}/title.basics.tsv") as f:
        f.write("tconst\ttitleType\tprimaryTitle\toriginalTitle\tisAdult\tstartYear\tendYear\truntimeMinutes\tgenres\n")
        for m in movie_ids[:-30]:                       # a few movies missing in IMDb
            t = f"tt{imdb_of[m]:07d}"
            f.write(f"{t}\tmovie\tIMDb \"Movie\" {m}\tOrig {m}\t0\t{years[m]}\t\\N\t{nv(rnd.choice([None, rnd.randint(70, 180)]))}\tDrama\n")
        for i in range(5000):                           # titles not in MovieLens
            f.write(f"tt9{i:06d}\ttvSeries\tShow {i}\tShow {i}\t0\t2001\t\\N\t\\N\tDrama\n")
    with tsv(f"{imdb}/title.ratings.tsv") as f:
        f.write("tconst\taverageRating\tnumVotes\n")
        for m in movie_ids[:-60]:
            f.write(f"tt{imdb_of[m]:07d}\t{rnd.randint(10, 100) / 10}\t{rnd.randint(5, 2000000)}\n")

    people = list(range(1, a.people + 1))
    directors = people[: a.people // 10]
    with tsv(f"{imdb}/name.basics.tsv") as f:
        f.write("nconst\tprimaryName\tbirthYear\tdeathYear\tprimaryProfession\tknownForTitles\n")
        for p in people[:-100]:                         # a few dangling nconsts
            by = rnd.choice([None, rnd.randint(1900, 2000)])
            dy = None if by is None or rnd.random() < 0.8 else by + rnd.randint(30, 90)
            f.write(f"nm{p:07d}\tPerson {p}\t{nv(by)}\t{nv(dy)}\t{','.join(rnd.sample(PROFS, rnd.randint(1, 3)))}\t\\N\n")
    with tsv(f"{imdb}/title.crew.tsv") as f, tsv(f"{imdb}/title.principals.tsv") as g:
        f.write("tconst\tdirectors\twriters\n")
        g.write("tconst\tordering\tnconst\tcategory\tjob\tcharacters\n")
        for m in movie_ids:
            t = f"tt{imdb_of[m]:07d}"
            ds = rnd.sample(directors, rnd.choice([1, 1, 1, 2]))
            ws = rnd.sample(people, rnd.randint(0, 3))
            f.write(f"{t}\t{','.join(f'nm{d:07d}' for d in ds)}\t{nv(','.join(f'nm{x:07d}' for x in ws) or None)}\n")
            for o in range(1, rnd.randint(4, 10)):
                cat = rnd.choice(CATS)
                ch = json.dumps(rnd.sample(["Hero", "Villain", "Sidekick", "Narrator", "Self"], rnd.randint(1, 2))) \
                    if cat in ("actor", "actress") else "\\N"
                g.write(f"{t}\t{o}\tnm{rnd.choice(people):07d}\t{cat}\t\\N\t{ch}\n")
    print(f"wrote {len(movie_ids)} movies, {n} ratings to {a.out}")


if __name__ == "__main__":
    main()
