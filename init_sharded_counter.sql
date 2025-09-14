-- Create sharded counter table
CREATE TABLE IF NOT EXISTS counter_shards (
    shard_id int PRIMARY KEY,
    value bigint NOT NULL DEFAULT 0
);

-- Ensure a default value for :shards if not provided from psql
\if :{?shards}
\else
\set shards 16
\endif

-- Reinitialize shards in a set-based way
TRUNCATE counter_shards;
INSERT INTO counter_shards (shard_id, value)
SELECT gs, 0
FROM generate_series(1, :shards::int) AS gs;
