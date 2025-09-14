-- Sharded counter increment with parametric number of shards (:shards) and sleeps in seconds
-- Required variables (must be provided via -D):
--   shards            -> number of shards (int)
--   sleep_s           -> critical section sleep in seconds (float, use 0 for none)
--   sleep_outside_s   -> outside critical section sleep in seconds (float, use 0 for none)
\set shard random(1, :shards)

-- Optional parallel work outside critical section
\sleep :sleep_outside_s

BEGIN;
SET LOCAL lock_timeout = '0';
SET LOCAL statement_timeout = '0';
SET LOCAL idle_in_transaction_session_timeout = '0';

SELECT value FROM counter_shards WHERE shard_id = :shard FOR UPDATE;
\sleep :sleep_s
UPDATE counter_shards SET value = value + 1 WHERE shard_id = :shard;
COMMIT;
