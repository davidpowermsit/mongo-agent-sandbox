// SQL to MongoDB: the 12 movies exercises, run in mongosh.
//
// Run all:      make exercises
// Practise:     make shell, then paste any query below (without the show(...) wrapper).
//
// In a script, a query returns a cursor, so show() turns it into an array and prints it.
function show(title, result) {
  print(`\n=== ${title} ===`);
  printjson(result && typeof result.toArray === "function" ? result.toArray() : result);
}

// 1. SQL: SELECT title, year FROM movies;
//    The 2nd argument of find() is the projection: the SELECT column list.
//    _id is always returned unless you exclude it with _id: 0.
show("1. title + year of all movies",
  db.movies.find({}, { title: 1, year: 1, _id: 0 }));

// 2. SQL: SELECT * FROM movies WHERE country = 'France';
//    The 1st argument of find() is the WHERE clause. Equality is just { field: value }.
show("2. movies from France",
  db.movies.find({ country: "France" }));

// 3. SQL: SELECT * FROM movies WHERE rating >= 8;
//    Comparison operators: $gt, $gte, $lt, $lte, $ne.
show("3. rating >= 8",
  db.movies.find({ rating: { $gte: 8 } }));

// 4. SQL: SELECT * FROM movies WHERE year < 2000;
show("4. year < 2000",
  db.movies.find({ year: { $lt: 2000 } }));

// 5. SQL: SELECT * FROM movies WHERE year BETWEEN 2000 AND 2024;
//    No BETWEEN: put two operators on the same field (both ends inclusive, like BETWEEN).
show("5. year 2000-2024",
  db.movies.find({ year: { $gte: 2000, $lte: 2024 } }));

// 6. SQL: SELECT * FROM movies WHERE country IN ('France', 'India');
//    (or: WHERE country = 'France' OR country = 'India')
//    $in is the short form of { $or: [{ country: "France" }, { country: "India" }] }.
show("6. France or India",
  db.movies.find({ country: { $in: ["France", "India"] } }));

// 7. SQL: SELECT * FROM movies WHERE country != 'United States';
//    Gotcha: $ne also matches documents that have no country field at all
//    (SQL's != never matches NULL). The validator makes that impossible here.
show("7. not United States",
  db.movies.find({ country: { $ne: "United States" } }));

// 8. SQL: SELECT * FROM movies WHERE country = 'United States' ORDER BY rating DESC;
//    sort(): 1 = ASC, -1 = DESC.
show("8. US movies by rating desc",
  db.movies.find({ country: "United States" }).sort({ rating: -1 }));

// 9. SQL: SELECT * FROM movies WHERE title LIKE 'The%';
//    LIKE becomes a regular expression; ^ anchors at the start.
//    Unlike SQLite's LIKE this is case-sensitive: use /^the/i to ignore case.
show("9. title starts with 'The'",
  db.movies.find({ title: /^The/ }));

// 10. SQL: SELECT COUNT(*) FROM movies;
show("10. total count",
  db.movies.countDocuments({}));

// 11. SQL: SELECT ROUND(AVG(rating), 2) FROM movies;
//     Aggregates use a pipeline. $group with _id: null = one group for all rows.
show("11. average rating (2 dp)",
  db.movies.aggregate([
    { $group: { _id: null, avg: { $avg: "$rating" } } },
    { $project: { _id: 0, avg: { $round: ["$avg", 2] } } },
  ]));

// 12. SQL: SELECT MIN(rating), MAX(rating) FROM movies;
show("12. min and max rating",
  db.movies.aggregate([
    { $group: { _id: null, min: { $min: "$rating" }, max: { $max: "$rating" } } },
    { $project: { _id: 0 } },
  ]));

// ---------------------------------------------------------------------------
// Bonus: users, two designs
// ---------------------------------------------------------------------------

// Embedded: the favourite movie is copied inside the user. No join needed,
// but if a movie's rating changes you must update every copy.
show("Bonus A. users_embedded (no join needed)",
  db.users_embedded.find({}, { _id: 0, name: 1, "favourite_movie.title": 1 }));

// Referenced: the user stores only movie_id (like a SQL foreign key).
// SQL: SELECT users.name, movies.title FROM users JOIN movies ON users.movie_ID = movies.id;
show("Bonus B. users_referenced + $lookup (= JOIN)",
  db.users_referenced.aggregate([
    { $lookup: { from: "movies", localField: "movie_id", foreignField: "_id", as: "movie" } },
    { $unwind: "$movie" }, // $lookup gives an array; turn it into one doc per match
    { $project: { _id: 0, name: 1, title: "$movie.title" } },
    { $sort: { name: 1 } }, // ORDER BY users.name: without it the order isn't guaranteed
  ]));

// GROUP BY: SELECT country, COUNT(*) FROM movies GROUP BY country ORDER BY 2 DESC;
show("Bonus C. GROUP BY country",
  db.movies.aggregate([
    { $group: { _id: "$country", count: { $sum: 1 } } },
    { $sort: { count: -1, _id: 1 } },
  ]));

// The validator at work: like a NOT NULL constraint, this insert is refused
// (no country, and year is text instead of an int).
print("\n=== Bonus D. validator rejects a bad insert ===");
try {
  db.movies.insertOne({ title: "Bad Movie", rating: 5.0, year: "2020" });
} catch (error) {
  print(`Rejected: ${error.message}`);
}
// Types in mongosh: a whole number like 2020 or 9 is stored as an int, a number
// with decimals like 7.5 as a double. So year can be written bare, but a
// whole-number rating needs Double(9) or the validator rejects it:
// db.movies.insertOne({ title: "Ok", rating: Double(9), year: 2020, country: "Ireland" })
