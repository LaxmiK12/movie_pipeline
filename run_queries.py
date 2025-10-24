import sqlite3

# Connect to the database (it will create movies.db if it doesn't exist)
conn = sqlite3.connect("movies.db")
cursor = conn.cursor()

# Read your queries from the SQL file
with open("queries.sql", "r") as file:
    sql_script = file.read()

# Execute the script
cursor.executescript(sql_script)

# Optional: Fetch results for SELECT queries
# Example: get all movies
cursor.execute("SELECT * FROM movies;")
rows = cursor.fetchall()
for row in rows:
    print(row)

# Commit changes and close connection
conn.commit()
conn.close()
