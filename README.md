# Movie Data Pipeline — Data Engineering Assignment

## Overview
This repository implements a **movie ETL pipeline** using the MovieLens "small" dataset and the OMDb API. The pipeline:

- Reads `movies.csv` and `ratings.csv`.
- Enriches movies with OMDb data (Director, Plot, BoxOffice, imdbID).
- Stores cleaned and enriched data in a **SQLite database**.
- Provides SQL queries to answer analytical questions.

---

## Project Files

- `etl.py` — Main ETL script (extract, transform, load). Uses caching for OMDb calls.  
- `schema.sql` — Database schema (CREATE TABLE statements).  
- `queries.sql` — SQL queries for analytical questions.  
- `requirements.txt` — Python dependencies.  
- `omdb_cache.json` — Generated cached OMDb responses.  
- `movies.db` — Generated SQLite database after ETL (optional to include).  

---

## Design Choices & Assumptions

- **Database**: SQLite is used for simplicity and reproducibility. Can be swapped with PostgreSQL/MySQL by updating the SQLAlchemy connection URL.  
- **Schema**: Normalized design with `movies`, `genres`, `movie_genres` (many-to-many), and `ratings` tables.  
- **OMDb Matching**: Queries OMDb by title and year (if available). Retries without year if a match is not found.  
- **Caching**: OMDb responses are cached in `omdb_cache.json` to avoid repeated API calls and make the script faster and idempotent.  
- **Idempotency**: Movies use a `movieId` unique constraint and are upserted; ratings for processed movieIds are cleared before insertion to avoid duplicates.  
- **Filters in Queries**: Optional `HAVING` clauses (minimum number of ratings) are used to avoid noisy results from items with very few ratings.

---

## Setup & How to Run

1. **Clone the repository** and place `movies.csv` and `ratings.csv` in the repo root.  

git clone <your-repo-link>
cd movie_pipeline

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set OMDb API key
$env:OMDB_API_KEY="your_api_key_here"  # Windows PowerShell
# OR on Mac/Linux
export OMDB_API_KEY="your_api_key_here"

# Run ETL
python etl.py

## Reproducing Results

- Running `python etl.py` will create `movies.db` with enriched movie data.
- OMDb responses are cached in `omdb_cache.json` to avoid hitting the API repeatedly.
- You can run `queries.sql` on the database to answer the analytical questions.

## Notes

- The OMDb free API has a **request limit** (1,000 requests per day). If you hit the limit, the script will skip further enrichment but still load CSV data and ratings.  
- Cached responses in `omdb_cache.json` help avoid repeated API calls and make reruns faster.  
- The pipeline is designed to be **idempotent**: running `etl.py` multiple times will not create duplicate movies or ratings.


