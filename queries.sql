-- 1. INNER JOIN: each post with its author
SELECT p.id, u.name, p.title
FROM posts p
JOIN users u ON u.id = p.user_id
ORDER BY p.id
LIMIT 5;

-- 2. LEFT JOIN: users who have no posts (expected: 5 rows)
SELECT u.id, u.name
FROM users u
LEFT JOIN posts p ON p.user_id = u.id
WHERE p.id IS NULL;

-- 3. GROUP BY + HAVING: users with more than 5 posts (expected: 5 rows of 10)
SELECT user_id, COUNT(*) AS post_count
FROM posts
GROUP BY user_id
HAVING COUNT(*) > 5;

-- 4. Subquery: posts with a title longer than the average
SELECT id, title
FROM posts
WHERE LENGTH(title) > (SELECT AVG(LENGTH(posts.title)) FROM posts);

-- 5. Window function: longest title per user (expected: 5 rows)
SELECT user_id, id, title
FROM (
    SELECT user_id, id, title,
           ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY LENGTH(title) DESC) AS rn
    FROM posts
) ranked
WHERE rn = 1;

-- 6. Query plan
EXPLAIN ANALYZE SELECT * FROM posts WHERE user_id = 3;