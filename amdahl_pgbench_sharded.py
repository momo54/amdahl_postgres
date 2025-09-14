import subprocess
import matplotlib.pyplot as plt
import re
import time
try:
    import psycopg2
except Exception as _e:
    raise SystemExit("Missing dependency: psycopg2-binary. Please install with: pip install psycopg2-binary")
from typing import Optional

# Configuration de base
DB_NAME = "amdahl"  # adapte si besoin
SCRIPT_FILE = "pgbench_update_sharded.sql"

# Paramètres sharded
SHARDS = 16
SLEEP_S = 1.0  # 10 ms => 0.01 s (mettre 0.0 pour désactiver)
SLEEP_OUTSIDE_S: Optional[float] = 0.0  # passer 0.0 si non utilisé

# Paramètres de la campagne
CLIENTS_LIST = [1, 25, 50, 100]
TOTAL_TRANSACTIONS = 100  # nombre total à répartir entre clients


def read_counter_sharded(dbname: str) -> Optional[int]:
    try:
        conn = psycopg2.connect(dbname=dbname)
        with conn.cursor() as cur:
            cur.execute("SELECT COALESCE(SUM(value),0) FROM counter_shards;")
            v = cur.fetchone()[0]
        conn.close()
        return int(v)
    except Exception as e:
        print(f"Erreur lecture compteur (sharded): {e}")
        return None


def run():
    results = []
    for clients in CLIENTS_LIST:
        tx_per_client = max(1, TOTAL_TRANSACTIONS // clients)
        print(f"Test SHARDED avec {clients} clients, {tx_per_client} transactions chacun…")
        cmd = [
            "pgbench",
            "-d", DB_NAME,
            "-c", str(clients),
            "-j", str(clients),
            "-t", str(tx_per_client),
            "-f", SCRIPT_FILE,
            "-D", f"shards={SHARDS}",
            "-D", f"sleep_s={SLEEP_S}",
        ]
        # Toujours passer la variable, pgbench script l'exige (mettre 0 pour désactiver)
        cmd += ["-D", f"sleep_outside_s={SLEEP_OUTSIDE_S if SLEEP_OUTSIDE_S is not None else 0.0}"]
        print("Commande pgbench :", " ".join(cmd))

        before_counter = read_counter_sharded(DB_NAME)

        start = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        end = time.perf_counter()
        measured_time = end - start
        output = proc.stdout + proc.stderr

        # Extraction TPS
        match_tps = re.search(r"including connections establishing: ([\d\.]+) tps", output)
        if not match_tps:
            match_tps = re.search(r"tps = ([\d\.]+)", output)
        tps = float(match_tps.group(1)) if match_tps else 0.0

        # Traitées
        match_done = re.search(r"number of transactions actually processed:\s*(\d+)(?:/\d+)?", output)
        processed = int(match_done.group(1)) if match_done else (tx_per_client * clients)

        # Temps total (pgbench)
        match_time = re.search(r"including connections establishing: [\d\.]+ tps.*?\((\d+\.\d+) sec\)", output, re.DOTALL)
        if not match_time:
            match_time = re.search(r"tps = [\d\.]+ \(including connections establishing\)\s*\((\d+\.\d+) sec\)", output, re.DOTALL)
        if match_time:
            total_time = float(match_time.group(1))
        elif tps > 0:
            total_time = (tx_per_client * clients) / tps
        else:
            total_time = measured_time

        after_counter = read_counter_sharded(DB_NAME)
        delta = (after_counter - before_counter) if (before_counter is not None and after_counter is not None) else None

        print(
            f"Clients: {clients}, TPS: {tps}, Processed: {processed}, "
            f"Total time: {total_time:.2f} s (measured: {measured_time:.2f} s)"
        )
        print(f"Compteur shards avant: {before_counter}, après: {after_counter}, delta: {delta}")

        results.append((clients, tps, processed, total_time, measured_time))

    # Graphiques
    clients_vals, tps_vals, processed_vals, total_times, measured_times = zip(*results)
    plt.figure(figsize=(10, 9))

    plt.subplot(3, 1, 1)
    plt.plot(clients_vals, total_times, marker='o', color='orange', label='Total time (s) (pgbench)')
    plt.plot(clients_vals, measured_times, marker='x', color='red', label='Measured wall time (s)')
    plt.xlabel("Number of clients")
    plt.ylabel("Time (s)")
    plt.title("Amdahl (Sharded Counter): Total Time vs Clients")
    plt.grid(True)
    plt.legend()

    plt.subplot(3, 1, 2)
    plt.plot(clients_vals, processed_vals, marker='s', color='steelblue', label='Processed transactions')
    plt.xlabel("Number of clients")
    plt.ylabel("Transactions")
    plt.title("Amdahl (Sharded Counter): Processed vs Clients")
    plt.grid(True)
    plt.legend()

    plt.subplot(3, 1, 3)
    plt.plot(clients_vals, tps_vals, marker='o', color='green', label='TPS')
    plt.xlabel("Number of clients")
    plt.ylabel("TPS")
    plt.title("Amdahl (Sharded Counter): TPS vs Clients")
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig("amdahl_sharded_time_processed_tps.png")
    # plt.show()


if __name__ == "__main__":
    run()
