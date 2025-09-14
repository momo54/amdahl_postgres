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
SCRIPT_FILE = "pgbench_update.sql"

# Paramètres de la campagne
CLIENTS_LIST = [1, 25, 50, 100]
TOTAL_TRANSACTIONS = 100  # nombre total à répartir entre clients


def read_counter_single(dbname: str) -> Optional[int]:
    """Lit la valeur du compteur unique (table counter)."""
    try:
        conn = psycopg2.connect(dbname=dbname)
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM counter WHERE id = 1;")
            v = cur.fetchone()[0]
        conn.close()
        return int(v)
    except Exception as e:
        print(f"Erreur lecture compteur: {e}")
        return None


def run():
    results = []
    for clients in CLIENTS_LIST:
        tx_per_client = max(1, TOTAL_TRANSACTIONS // clients)
        print(f"Test avec {clients} clients, {tx_per_client} transactions chacun…")
        cmd = [
            "pgbench",
            "-d", DB_NAME,
            "-c", str(clients),
            "-j", str(clients),
            "-t", str(tx_per_client),
            "-f", SCRIPT_FILE,
        ]
        print("Commande pgbench :", " ".join(cmd))

        before_counter = read_counter_single(DB_NAME)

        start = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        end = time.perf_counter()
        measured_time = end - start
        output = proc.stdout + proc.stderr

        # Extraction TPS (formats possibles)
        match_tps = re.search(r"including connections establishing: ([\d\.]+) tps", output)
        if not match_tps:
            match_tps = re.search(r"tps = ([\d\.]+)", output)
        tps = float(match_tps.group(1)) if match_tps else 0.0

        # Nombre de transactions réellement traitées
        match_done = re.search(r"number of transactions actually processed:\s*(\d+)(?:/\d+)?", output)
        processed = int(match_done.group(1)) if match_done else (tx_per_client * clients)

        # Temps total vu par pgbench
        match_time = re.search(r"including connections establishing: [\d\.]+ tps.*?\((\d+\.\d+) sec\)", output, re.DOTALL)
        if not match_time:
            match_time = re.search(r"tps = [\d\.]+ \(including connections establishing\)\s*\((\d+\.\d+) sec\)", output, re.DOTALL)
        if match_time:
            total_time = float(match_time.group(1))
        elif tps > 0:
            total_time = (tx_per_client * clients) / tps
        else:
            total_time = measured_time

        after_counter = read_counter_single(DB_NAME)
        delta = (after_counter - before_counter) if (before_counter is not None and after_counter is not None) else None

        print(
            f"Clients: {clients}, TPS: {tps}, Processed: {processed}, "
            f"Total time: {total_time:.2f} s (measured: {measured_time:.2f} s)"
        )
        print(f"Compteur avant: {before_counter}, après: {after_counter}, delta: {delta}")

        results.append((clients, tps, processed, total_time, measured_time))

    # Graphiques
    clients_vals, tps_vals, processed_vals, total_times, measured_times = zip(*results)
    plt.figure(figsize=(10, 9))

    plt.subplot(3, 1, 1)
    plt.plot(clients_vals, total_times, marker='o', color='orange', label='Total time (s) (pgbench)')
    plt.plot(clients_vals, measured_times, marker='x', color='red', label='Measured wall time (s)')
    plt.xlabel("Number of clients")
    plt.ylabel("Time (s)")
    plt.title("Amdahl (Single Counter): Total Time vs Clients")
    plt.grid(True)
    plt.legend()

    plt.subplot(3, 1, 2)
    plt.plot(clients_vals, processed_vals, marker='s', color='steelblue', label='Processed transactions')
    plt.xlabel("Number of clients")
    plt.ylabel("Transactions")
    plt.title("Amdahl (Single Counter): Processed vs Clients")
    plt.grid(True)
    plt.legend()

    plt.subplot(3, 1, 3)
    plt.plot(clients_vals, tps_vals, marker='o', color='green', label='TPS')
    plt.xlabel("Number of clients")
    plt.ylabel("TPS")
    plt.title("Amdahl (Single Counter): TPS vs Clients")
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig("amdahl_single_time_processed_tps.png")
    # plt.show()


if __name__ == "__main__":
    run()
