-- 使用 psql -v uid=1 -f queries.sql；uid 为目标用户 ID
SELECT id, title, created_at, updated_at FROM conversations
WHERE user_id = :uid ORDER BY updated_at DESC, id DESC;

SELECT m.id, m.role, m.content, m.created_at, c.id AS conversation_id, c.title
FROM messages m JOIN conversations c ON c.id = m.conversation_id
WHERE c.user_id = :uid ORDER BY m.id;

SELECT u.id, u.name, COUNT(m.id) AS message_count
FROM users u LEFT JOIN conversations c ON c.user_id = u.id
LEFT JOIN messages m ON m.conversation_id = c.id
GROUP BY u.id, u.name ORDER BY message_count DESC, u.id;
