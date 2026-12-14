-- AI-assisted (Copilot), checked by me.
-- Q1
SELECT id, title, author
FROM books
WHERE category = 'Tamil'
ORDER BY title ASC;

-- Q2
SELECT category, COUNT(*) AS book_count
FROM books
GROUP BY category
ORDER BY category;

-- Q3
SELECT l.id, b.title, m.name, l.due_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL
ORDER BY l.due_on ASC;

-- Q4
SELECT l.id, b.title, m.name, l.due_on
FROM loans AS l
JOIN books AS b ON b.id = l.book_id
JOIN members AS m ON m.id = l.member_id
WHERE l.returned_on IS NULL
  AND l.due_on < '2026-12-06'
ORDER BY l.due_on ASC;

-- Q5
SELECT b.id, b.title, b.copies, b.copies - COUNT(l.id) AS available
FROM books AS b
LEFT JOIN loans AS l
    ON l.book_id = b.id
   AND l.returned_on IS NULL
GROUP BY b.id, b.title, b.copies
ORDER BY b.id;

-- Q6
SELECT m.name, SUM(l.fine) AS total_fine
FROM members AS m
JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id, m.name
HAVING SUM(l.fine) > 0
ORDER BY total_fine DESC;
