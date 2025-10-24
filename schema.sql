-- schema.sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movieId INTEGER UNIQUE NOT NULL,      -- MovieLens movieId
    title TEXT NOT NULL,
    year INTEGER,
    imdb_id TEXT,
    director TEXT,
    plot TEXT,
    box_office TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS genres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS movie_genres (
    movie_id INTEGER NOT NULL,
    genre_id INTEGER NOT NULL,
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    userId INTEGER NOT NULL,
    movieId INTEGER NOT NULL, -- refers to MovieLens movieId
    rating REAL NOT NULL,
    timestamp INTEGER,
    FOREIGN KEY (movieId) REFERENCES movies(movieId) ON DELETE CASCADE
);

-- Indexes to speed up queries
CREATE INDEX IF NOT EXISTS idx_ratings_movieId ON ratings(movieId);
CREATE INDEX IF NOT EXISTS idx_movies_movieId ON movies(movieId);
CREATE INDEX IF NOT EXISTS idx_genres_name ON genres(name);
