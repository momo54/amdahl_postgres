BEGIN;
-- Ensure no timeouts will abort the transaction while waiting on locks
SET LOCAL lock_timeout = '0';
SET LOCAL statement_timeout = '0';
SET LOCAL idle_in_transaction_session_timeout = '0';

-- Lock the row to hold the critical section during the sleep
SELECT value FROM counter WHERE id = 1 FOR UPDATE;
-- section critique (~1s)
\sleep 1
UPDATE counter SET value = value + 1 WHERE id = 1;
COMMIT;