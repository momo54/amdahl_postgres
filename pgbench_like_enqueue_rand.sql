-- Enqueue like with random user_id; appends delta (+1) only if the source row was inserted
-- Required variables: users (int), post_id (int)
\set user_id random(1, :users)

BEGIN;
WITH ins AS (
  INSERT INTO likes(user_id, post_id)
  VALUES (:user_id, :post_id)
  ON CONFLICT DO NOTHING
  RETURNING post_id
)
INSERT INTO post_counter_deltas(post_id, delta)
SELECT :post_id, 1 FROM ins;
COMMIT;
