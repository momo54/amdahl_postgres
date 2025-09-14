-- Canonical source of truth: unique likes
CREATE TABLE IF NOT EXISTS likes (
  user_id   bigint NOT NULL,
  post_id   bigint NOT NULL,
  created_at timestamptz DEFAULT now(),
  PRIMARY KEY (user_id, post_id)
);

-- Materialized counters (derived)
CREATE TABLE IF NOT EXISTS post_counters (
  post_id bigint PRIMARY KEY,
  cnt     bigint NOT NULL DEFAULT 0
);

-- Append-only deltas queue
CREATE TABLE IF NOT EXISTS post_counter_deltas (
  id        bigserial PRIMARY KEY,
  post_id   bigint NOT NULL,
  delta     smallint NOT NULL,  -- +1 like, -1 unlike
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_post_counter_deltas_post ON post_counter_deltas(post_id);