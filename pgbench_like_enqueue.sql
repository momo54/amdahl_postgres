-- Simule un 'like' async: on écrit la source (likes) et on enfile un delta +1
-- Variables requises: user_id, post_id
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