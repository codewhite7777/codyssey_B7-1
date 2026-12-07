-- 대화 로그 확인용 SQL
-- 실행: sqlite3 chatbot.db < scripts/check_logs.sql
--   (sqlite3 명령어가 없으면: python -m scripts.check_logs)

-- 1. 최근 대화 로그 20개 (누가, 언제, 무엇을 묻고, 어떤 답을 받았는지)
SELECT c.id AS chat_id,
       u.username,
       c.created_at,
       substr(c.question, 1, 40) AS question,
       substr(c.answer, 1, 60) AS answer
FROM chats c
JOIN users u ON u.id = c.user_id
ORDER BY c.id DESC
LIMIT 20;

-- 2. 사용자별 대화 수와 마지막 대화 시각
SELECT u.id AS user_id,
       u.username,
       COUNT(c.id) AS chat_count,
       MAX(c.created_at) AS last_chat_at
FROM users u
LEFT JOIN chats c ON c.user_id = u.id
GROUP BY u.id
ORDER BY chat_count DESC;
