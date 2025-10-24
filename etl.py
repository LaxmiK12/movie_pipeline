# etl.py
import os
import time
import json
from pathlib import Path
import pandas as pd
import requests
from sqlalchemy import create_engine, text

# --------- CONFIG ---------
DB_PATH = "movies.db"
MOVIES_CSV = "movies.csv"
RATINGS_CSV = "ratings.csv"
OMDB_API_KEY = os.environ.get("OMDB_API_KEY", "")
OMDB_CACHE_FILE = "omdb_cache.json"
OMDB_SLEEP = 0.25
# --------------------------

if not OMDB_API_KEY:
    raise SystemExit(
        "Please set OMDB_API_KEY environment variable before running. "
        "Get a free key at http://www.omdbapi.com/"
    )

# ---------- Helper functions ----------
def load_cache():
    if Path(OMDB_CACHE_FILE).exists():
        return json.loads(Path(OMDB_CACHE_FILE).read_text(encoding="utf-8"))
    return {}

def save_cache(cache):
    Path(OMDB_CACHE_FILE).write_text(json.dumps(cache, indent=2), encoding="utf-8")

def query_omdb(title, year=None):
    key = f"{title}||{year}"
    if key in CACHE:
        return CACHE[key]

    params = {"apikey": OMDB_API_KEY, "t": title}
    if year:
        params["y"] = str(year)

    try:
        resp = requests.get("http://www.omdbapi.com/", params=params, timeout=10)
        data = resp.json()
    except Exception as e:
        data = {"Response": "False", "Error": str(e)}

    CACHE[key] = data
    time.sleep(OMDB_SLEEP)
    return data

def split_title_year(full_title):
    year = None
    title = full_title
    if full_title.strip().endswith(")"):
        idx = full_title.strip().rfind("(")
        if idx != -1:
            maybe_year = full_title[idx + 1 : -1]
            if maybe_year.isdigit():
                year = int(maybe_year)
                title = full_title[:idx].strip()
    return title, year

# ---------- Database setup ----------
engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, future=True)
CACHE = load_cache()

def prepare_db():
    schema_file = Path("schema.sql")
    if not schema_file.exists():
        raise SystemExit("schema.sql not found. Make sure schema.sql is present.")

    sql_text = schema_file.read_text(encoding="utf-8")
    sql_statements = [stmt.strip() for stmt in sql_text.split(";") if stmt.strip()]

    with engine.begin() as conn:
        for stmt in sql_statements:
            conn.execute(text(stmt))

def upsert_movie(movie_row):
    with engine.begin() as conn:
        stmt = text("""
        INSERT INTO movies (movieId, title, year, imdb_id, director, plot, box_office, created_at)
        VALUES (:movieId, :title, :year, :imdb_id, :director, :plot, :box_office, CURRENT_TIMESTAMP)
        ON CONFLICT(movieId) DO UPDATE SET
          title=excluded.title,
          year=excluded.year,
          imdb_id=COALESCE(excluded.imdb_id, movies.imdb_id),
          director=COALESCE(excluded.director, movies.director),
          plot=COALESCE(excluded.plot, movies.plot),
          box_office=COALESCE(excluded.box_office, movies.box_office)
        """)
        conn.execute(stmt, movie_row)
        r = conn.execute(
            text("SELECT id FROM movies WHERE movieId = :m"), {"m": movie_row["movieId"]}
        ).mappings().first()
        return r["id"] if r else None

def ensure_genre(name):
    with engine.begin() as conn:
        r = conn.execute(text("SELECT id FROM genres WHERE name = :n"), {"n": name}).mappings().first()
        if r:
            return r["id"]
        ins = conn.execute(text("INSERT INTO genres (name) VALUES (:n)"), {"n": name})
        return ins.lastrowid

def ensure_movie_genre(movie_db_id, genre_id):
    with engine.begin() as conn:
        conn.execute(text("""
            INSERT OR IGNORE INTO movie_genres (movie_id, genre_id)
            VALUES (:m, :g)
        """), {"m": movie_db_id, "g": genre_id})

def load_ratings(ratings_df):
    with engine.begin() as conn:
        # Get all existing movieIds
        existing_movie_ids = [row['movieId'] for row in conn.execute(text("SELECT movieId FROM movies")).mappings()]
        existing_set = set(existing_movie_ids)

        # Filter ratings to only include existing movies
        ratings_df = ratings_df[ratings_df['movieId'].isin(existing_set)]

        if not ratings_df.empty:
            insert_stmt = text("""
                INSERT INTO ratings (userId, movieId, rating, timestamp)
                VALUES (:userId, :movieId, :rating, :timestamp)
            """)
            records = ratings_df.to_dict(orient="records")
            conn.execute(insert_stmt, records)

# ---------- ETL ----------
def main():
    print("Preparing DB...")
    prepare_db()

    print("Reading CSVs...")
    movies_df = pd.read_csv(MOVIES_CSV)
    ratings_df = pd.read_csv(RATINGS_CSV)

    print(f"Movies: {len(movies_df)}, Ratings: {len(ratings_df)}")

    # Split title/year
    movies_df[['clean_title', 'year']] = movies_df['title'].apply(
        lambda x: pd.Series(split_title_year(x))
    )

    # Insert movies & genres
    for idx, row in movies_df.iterrows():
        ml_movieId = int(row['movieId'])
        full_title = row['clean_title']
        year = int(row['year']) if pd.notna(row['year']) else None
        genres = row['genres']

        print(f"Processing movie: {full_title} ({year})")

        omdb = query_omdb(full_title, year)

        if omdb.get("Response") == "False":
            if "Request limit reached" in omdb.get("Error", ""):
                print("OMDb request limit reached, skipping further enrichment.")
                break
            elif year:
                omdb = query_omdb(full_title, None)

        movie_row = {
            "movieId": ml_movieId,
            "title": full_title,
            "year": year,
            "imdb_id": omdb.get("imdbID") if omdb.get("Response")=="True" else None,
            "director": omdb.get("Director") if omdb.get("Response")=="True" else None,
            "plot": omdb.get("Plot") if omdb.get("Response")=="True" else None,
            "box_office": omdb.get("BoxOffice") if omdb.get("Response")=="True" else None
        }

        db_row_id = upsert_movie(movie_row)

        if isinstance(genres, str) and genres != "(no genres listed)":
            genre_names = [g.strip() for g in genres.split("|") if g.strip()]
            for gname in genre_names:
                gid = ensure_genre(gname)
                ensure_movie_genre(db_row_id, gid)

    save_cache(CACHE)
    print("OMDb cache saved.")

    print("Loading ratings...")
    ratings_df = ratings_df[['userId', 'movieId', 'rating', 'timestamp']]
    load_ratings(ratings_df)
    print("ETL finished successfully!")

if __name__ == "__main__":
    main()


