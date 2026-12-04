#!/usr/bin/env python3
"""Before/after-index EXPLAIN ANALYZE experiment for queries/q*.sql.

Automates the README "Workflow" steps 2-4:
  1. drop the tuning indexes (schema/drop_indexes.sql)     -> results/before/
  2. run every query: warm-up run(s), then N timed runs with
     EXPLAIN (ANALYZE, BUFFERS); the median is reported
  3. create the tuning indexes (schema/indexes.sql)         -> results/after/
  4. run every query again the same way
Writes
  results/before/q01_....txt, results/after/q01_....txt   plan of the last run
  results/timings.csv     every timed run
  results/summary.csv     median before/after per query + speedup + how rating was read
  results/run_info.json   machine, PostgreSQL version, settings, parameters

Queries keep Kefa's psql variables (:target_user, :movie_id, :'person_name');
the runner fills them in from --param (defaults below).

Connection: --dsn, or the usual PG* environment variables, e.g. with Docker:
  PGHOST=localhost PGPORT=5432 PGUSER=cis556_movies PGPASSWORD=... PGDATABASE=moviedb

Examples
  python3 experiments/run_explain.py                     # full before/after, 5 runs each
  python3 experiments/run_explain.py --phase after       # only the current (indexed) state
  python3 experiments/run_explain.py --only q03 q06 --runs 3
  python3 experiments/run_explain.py --param target_user=42 --param "person_name=Greta Gerwig"
"""
import argparse, csv, json, platform, re, statistics, sys, time
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_PARAMS = {
    "target_user": "1",                    # ML-25M user 1: an ordinary user (~70 ratings)
    "movie_id": "1",                       # Toy Story
    "person_name": "Christopher Nolan",
}


def fill_params(sql, params):
    """Replace psql variables :name and :'name' (but not :: casts)."""
    def rep(m):
        quoted, name = m.group(1) is not None, m.group(2)
        if name not in params:
            return m.group(0)
        v = params[name]
        return "'" + v.replace("'", "''") + "'" if quoted else v
    return re.sub(r"(?<![:\w]):(')?([A-Za-z_]\w*)'?(?!:)", rep, sql)


def clean(sql):
    lines = [l for l in sql.splitlines() if not l.strip().startswith(("--", "\\"))]
    return "\n".join(lines).strip().rstrip(";").strip()


def run_sql_file(conn, path):
    """Run a plain .sql file statement by statement (psql meta-commands skipped)."""
    text = "\n".join(l for l in Path(path).read_text().splitlines()
                     if not l.lstrip().startswith("\\"))
    text = re.sub(r"--[^\n]*", "", text)
    for stmt in (s.strip() for s in text.split(";")):
        if stmt:
            conn.execute(stmt)


def rating_access(plan):
    """How the big `rating` table was read, e.g. 'Index Only Scan using idx_rating_movie'."""
    def walk(n):
        yield n
        for c in n.get("Plans", []):
            yield from walk(c)
    out = []
    for n in walk(plan["Plan"]):
        if n.get("Relation Name") == "rating":
            lab = n["Node Type"] + (f" using {n['Index Name']}" if "Index Name" in n else "")
            if lab not in out:
                out.append(lab)
    return " + ".join(out) or "-"


def run_phase(conn, phase, queries, params, warmup, runs, outdir, writer):
    res = {}
    for q in queries:
        sql = clean(fill_params(q.read_text(), params))
        for _ in range(warmup):
            conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}").fetchall()
        times = []
        for i in range(1, runs + 1):
            doc = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}").fetchone()[0]
            plan = (doc if isinstance(doc, list) else json.loads(doc))[0]
            times.append(plan["Execution Time"])
            writer.writerow([phase, q.stem, i, f"{plan['Planning Time']:.3f}",
                             f"{plan['Execution Time']:.3f}", rating_access(plan)])
        text = "\n".join(r[0] for r in conn.execute(f"EXPLAIN (ANALYZE, BUFFERS) {sql}").fetchall())
        med = statistics.median(times)
        (outdir / phase / f"{q.stem}.txt").write_text(
            f"-- {q.stem} [{phase} indexes]  median execution time over {runs} runs: {med:.1f} ms\n"
            f"-- runs (ms): {', '.join(f'{t:.1f}' for t in times)}\n\n{sql};\n\n{text}\n")
        res[q.stem] = (med, rating_access(plan))
        print(f"  {phase:6s} {q.stem:30s} {med:11.1f} ms   rating: {res[q.stem][1]}")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dsn", default="", help="libpq connection string (default: PG* env vars)")
    ap.add_argument("--phase", choices=["both", "before", "after"], default="both",
                    help="both = drop indexes, run, create indexes, run (default)")
    ap.add_argument("--runs", type=int, default=5, help="timed runs per query (median reported)")
    ap.add_argument("--warmup", type=int, default=1, help="untimed runs first, to warm the cache")
    ap.add_argument("--only", nargs="*", help="query file prefixes, e.g. q03 q06")
    ap.add_argument("--param", action="append", default=[], help="name=value for psql variables")
    ap.add_argument("--no-parallel", action="store_true", help="SET max_parallel_workers_per_gather = 0")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()

    params = dict(DEFAULT_PARAMS)
    for kv in a.param:
        k, _, v = kv.partition("=")
        params[k.strip()] = v
    queries = sorted((ROOT / "queries").glob("q*.sql"))
    if a.only:
        queries = [q for q in queries if any(q.stem.startswith(p) for p in a.only)]
    if not queries:
        sys.exit("no queries found")

    out = Path(a.out)
    for ph in ("before", "after"):
        (out / ph).mkdir(parents=True, exist_ok=True)
    conn = psycopg.connect(a.dsn, autocommit=True)
    conn.execute("SET jit = off")          # JIT compile time is noise for this comparison
    if a.no_parallel:
        conn.execute("SET max_parallel_workers_per_gather = 0")

    info = {
        "machine": platform.node(), "os": platform.platform(), "started": time.strftime("%Y-%m-%d %H:%M:%S"),
        "server": conn.execute("SELECT version()").fetchone()[0],
        "row_counts": {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                       for t in ("movie", "person", "users", "rating", "tag", "credit")},
        "settings": {s: conn.execute(f"SHOW {s}").fetchone()[0] for s in
                     ("shared_buffers", "work_mem", "effective_cache_size",
                      "max_parallel_workers_per_gather", "random_page_cost", "jit")},
        "params": params, "runs": a.runs, "warmup": a.warmup,
    }
    (out / "run_info.json").write_text(json.dumps(info, indent=2))
    print(f"{info['server'][:70]}\nrows: {info['row_counts']}\n")

    phases = ["before", "after"] if a.phase == "both" else [a.phase]
    results = {}
    with open(out / "timings.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["phase", "query", "run", "planning_ms", "execution_ms", "rating_access"])
        for ph in phases:
            if a.phase == "both":
                fname = "drop_indexes.sql" if ph == "before" else "indexes.sql"
                print(f"[{ph}] running schema/{fname} ...")
                t0 = time.time()
                run_sql_file(conn, ROOT / "schema" / fname)
                print(f"  done in {time.time() - t0:.1f} s")
            results[ph] = run_phase(conn, ph, queries, params, a.warmup, a.runs, out, w)

    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query", "before_ms", "after_ms", "speedup", "before_rating_access", "after_rating_access"])
        print("\n| Query | Before (ms) | After (ms) | Speedup |\n|---|---:|---:|---:|")
        for q in queries:
            b = results.get("before", {}).get(q.stem)
            af = results.get("after", {}).get(q.stem)
            sp = f"{b[0] / af[0]:.1f}x" if b and af and af[0] > 0 else ""
            w.writerow([q.stem, f"{b[0]:.1f}" if b else "", f"{af[0]:.1f}" if af else "", sp,
                        b[1] if b else "", af[1] if af else ""])
            print(f"| {q.stem} | {b[0]:.1f} | {af[0]:.1f} | {sp} |" if b and af else
                  f"| {q.stem} | {b[0] if b else ''} | {af[0] if af else ''} | |")
    print(f"\nresults written to {out}")


if __name__ == "__main__":
    sys.exit(main())
