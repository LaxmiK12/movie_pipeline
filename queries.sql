-- queries.sql

-- 1) Which movie has the highest average rating?
SELECT m.title, m.year, AVG(r.rating) AS avg_rating, COUNT(r.rating) AS num_ratings
FROM ratings r
JOIN movies m ON m.movieId = r.movieId
GROUP BY r.movieId
HAVING COUNT(r.rating) >= 5  -- optional: require at least 5 ratings to avoid tiny-sample noise
ORDER BY avg_rating DESC
LIMIT 1;

-- 2) Top 5 movie genres that have the highest average rating
SELECT g.name AS genre, AVG(r.rating) AS avg_rating, COUNT(r.rating) AS num_ratings
FROM ratings r
JOIN movies m ON m.movieId = r.movieId
JOIN movie_genres mg ON mg.movie_id = m.id
JOIN genres g ON g.id = mg.genre_id
GROUP BY g.id
HAVING COUNT(r.rating) >= 20  -- optional filter to avoid rare genres dominating
ORDER BY avg_rating DESC
LIMIT 5;

-- 3) Who is the director with the most movies in this dataset?
SELECT director, COUNT(*) AS movie_count
FROM movies
WHERE director IS NOT NULL AND director != ''
GROUP BY director
ORDER BY movie_count DESC
LIMIT 1;

-- 4) What is the average rating of movies released each year?
SELECT m.year, AVG(r.rating) AS avg_rating, COUNT(r.rating) AS num_ratings
FROM ratings r
JOIN movies m ON m.movieId = r.movieId
WHERE m.year IS NOT NULL
GROUP BY m.year
ORDER BY m.year;
