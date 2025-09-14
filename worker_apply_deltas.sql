-- One pass to apply a batch of deltas. Run this in a loop from an external worker.
BEGIN;
WITH batch AS (
  SELECT id, post_id, delta
  FROM post_counter_deltas
  ORDER BY id
  LIMIT 1000
  FOR UPDATE SKIP LOCKED
), agg AS (
  SELECT post_id, SUM(delta) AS sum_delta
  FROM batch
  GROUP BY post_id
)
INSERT INTO post_counters(post_id, cnt)
SELECT post_id, sum_delta FROM agg
ON CONFLICT (post_id) DO UPDATE
SET cnt = post_counters.cnt + EXCLUDED.cnt;

DELETE FROM post_counter_deltas
WHERE id IN (SELECT id FROM batch);
COMMIT;