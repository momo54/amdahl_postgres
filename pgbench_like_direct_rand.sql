-- Direct like with random user_id; increments the derived counter immediately (atomic)
-- Required variables: users (int), post_id (int)
\set user_id random(1, :users)
-- Expect -D post_id=... from command line

BEGIN;
WITH ins AS (
  INSERT INTO likes(user_id, post_id)
  VALUES (:user_id, :post_id)
  ON CONFLICT DO NOTHING
  RETURNING post_id
)
INSERT INTO post_counters(post_id, cnt)
SELECT :post_id, 1 FROM ins
ON CONFLICT (post_id) DO UPDATE
SET cnt = post_counters.cnt + EXCLUDED.cnt;
COMMIT;
