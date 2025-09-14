# NOTES — Expériences Amdahl, Compteurs, et Patterns d’écriture

Date: 2025-09-14

## Objectifs et scénario
- Mesurer l’impact de la contention sur un compteur partagé dans PostgreSQL et illustrer la loi d’Amdahl.
- Baseline: compteur unique (ligne chaude) incrémenté par des clients en parallèle via pgbench.
- Réduire la fraction séquentielle: sharder le compteur et/ou déplacer l’incrément hors du hot path (enqueue de deltas).

## Artefacts créés
- SQL
  - `init_counter.sql`: table `counter(id, value)` + seed.
  - `pgbench_update.sql`: transaction avec `SELECT … FOR UPDATE`, `\sleep 1`, `UPDATE`.
  - `init_sharded_counter.sql`: table `counter_shards(shard_id, value)` et init via `generate_series(1, :shards)`.
  - `pgbench_update_sharded.sql`: incrément sharded; variables requises: `shards`, `sleep_s`, `sleep_outside_s`.
  - `init_derived_counter.sql`: schéma pour compteur dérivé: `likes`, `post_counters`, `post_counter_deltas`.
  - `pgbench_like_direct.sql`: like direct (atomicité avec CTE + RETURNING) + upsert sur `post_counters`.
  - `pgbench_like_enqueue.sql`: like via enqueue d’un delta (+1) (atomicité avec CTE + RETURNING).
  - `worker_apply_deltas.sql`: application des deltas en batch (FOR UPDATE SKIP LOCKED, agrégation, upsert, delete) — à boucler côté worker.
- Python
  - `amdahl_pgbench_single.py`: runner single; génère `amdahl_single_time_processed_tps.png`.
  - `amdahl_pgbench_sharded.py`: runner sharded; génère `amdahl_sharded_time_processed_tps.png`.
  - `amdahl_pgbench_plot.py`: ancien runner combiné (gardé pour compat) avec note d’usage.
  - `requirements.txt`: `matplotlib`, `psycopg2-binary`.
- Docs
  - `README.md`: instructions complètes (single, sharded, derived counter + appendix).
  - `NOTES.md`: ce résumé.

## Points techniques clés
- pgbench `\sleep`:
  - Certaines versions n’acceptent pas `ms`; utiliser secondes sans unité, p.ex. `\sleep 1`. Ne pas laisser un commentaire sur la même ligne.
- Scripts pgbench:
  - Single: `pgbench_update.sql` tient un verrou de ligne pendant `\sleep` (section critique), expose bien la file d’attente de verrous quand les clients augmentent.
  - Sharded: `pgbench_update_sharded.sql` exige `-D shards=… -D sleep_s=… -D sleep_outside_s=…` (mettre 0 pour désactiver). Pas de `\if` (non supporté par certaines versions).
  - Deltas: `pgbench_like_direct.sql` vs `pgbench_like_enqueue.sql` pour comparer RMW vs append-only.
- Init sharded:
  - Remplacé un DO/PLpgSQL non compatible avec `:shards` par `TRUNCATE + INSERT SELECT generate_series(1, :shards::int)` avec valeur par défaut via `\set`.

## Mesure et visualisation
- Les runners Python:
  - Distribuent un total de transactions sur une liste de clients.
  - Parsent TPS/processed/temps total (stdout+stderr), mesurent le wall time, et lisent les compteurs avant/après (single: `counter`, sharded: `SUM(counter_shards)`).
  - Génèrent 3 graphes: temps total (pgbench + mesuré), transactions procesées, TPS.
- Résultats attendus:
  - Single: plateau (la section critique devient goulot) — Amdahl.
  - Sharded: meilleure montée avec le nombre de shards (réduction de la fraction séquentielle effective).

## RMW (read-modify-write) vs write-only (enqueue)
- Incrément direct (+1) est un RMW: il faut LIRE puis ÉCRIRE en garantissant l’absence d’interférence (verrou de ligne sous Postgres) — contention élevée sur clé chaude.
- Enqueue de delta est write-only: INSERT append-only (pas de lecture du compteur) → parallélisable, peu de contention IMMEDIATE. Les workers agrègent les deltas et font des upserts par lot.
- Atomicité assurée via CTE `INSERT … RETURNING`:
  - Direct: upsert `post_counters` uniquement si `likes` a inséré.
  - Enqueue: émettre le delta uniquement si `likes` a inséré.

## Patterns associés (industrie)
- Write-behind / write buffering, CQRS + Event Sourcing, Outbox + CDC, Kafka/Pulsar (log-structured), counter sharding.
- Bonnes pratiques: idempotence, ordre par clé, SKIP LOCKED pour paralléliser les workers, monitoring backlog/lag, partitionnement/purge, sharding par hot key.

## Commandes utiles (exemples)
- Single:
  - `pgbench -n -d amdahl -c 10 -j 10 -t 10000 -f pgbench_update.sql`
  - `python amdahl_pgbench_single.py`
- Sharded:
  - `psql -d amdahl -v shards=16 -f init_sharded_counter.sql`
  - `pgbench -n -d amdahl -c 32 -j 32 -t 10 -f pgbench_update_sharded.sql -D shards=16 -D sleep_s=0.01 -D sleep_outside_s=0`
  - `python amdahl_pgbench_sharded.py`
- Derived counter:
  - `psql -d amdahl -f init_derived_counter.sql`
  - Direct: `pgbench -n -d amdahl -c 50 -j 50 -t 1000 -f pgbench_like_direct.sql -D user_id=1 -D post_id=42`
  - Enqueue: `pgbench -n -d amdahl -c 50 -j 50 -t 1000 -f pgbench_like_enqueue.sql -D user_id=1 -D post_id=42`
  - Worker (une passe): `psql -d amdahl -f worker_apply_deltas.sql`

## Sujets potentiels next steps
- Benchmarker “direct vs enqueue” automatisé (Python) avec graphes comparatifs.
- Sharding dynamique et comparaison de l’alpha (fraction séquentielle) dérivée empiriquement.
- LISTEN/NOTIFY pour réveil des workers et latence minimale.
- Partitionnement de la file `post_counter_deltas` et purge batch.
