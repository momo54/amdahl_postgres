-- Simule un 'like' direct: on écrit la source (likes) et on incrémente le compteur dérivé immédiatement
-- Variables requises: user_id, post_id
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