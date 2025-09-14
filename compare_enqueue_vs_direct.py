import subprocess
import re
import time
import matplotlib.pyplot as plt

DB_NAME = "amdahl"
POST_ID = 42
USERS = 10000  # espace d'IDs utilisateurs
CLIENTS_LIST = [1, 10, 25, 50, 100]
TX_PER_CLIENT = 100

SCRIPTS = {
    "direct": "pgbench_like_direct_rand.sql",
    "enqueue": "pgbench_like_enqueue_rand.sql",
}

def run_pgbench(script: str, clients: int) -> dict:
    cmd = [
        "pgbench", "-n",
        "-d", DB_NAME,
        "-c", str(clients),
        "-j", str(clients),
        "-t", str(TX_PER_CLIENT),
        "-f", script,
        "-D", f"post_id={POST_ID}",
        "-D", f"users={USERS}",
    ]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    t1 = time.perf_counter()
    out = proc.stdout + proc.stderr
    # tps
    m = re.search(r"including connections establishing: ([\d\.]+) tps", out)
    if not m:
        m = re.search(r"tps = ([\d\.]+)", out)
    tps = float(m.group(1)) if m else 0.0
    # processed
    m2 = re.search(r"number of transactions actually processed:\s*(\d+)(?:/\d+)?", out)
    processed = int(m2.group(1)) if m2 else clients * TX_PER_CLIENT
    return {
        "tps": tps,
        "processed": processed,
        "wall": t1 - t0,
        "stdout": out,
        "rc": proc.returncode,
        "cmd": " ".join(cmd),
    }

def main():
    results = {k: [] for k in SCRIPTS.keys()}
    for clients in CLIENTS_LIST:
        for name, script in SCRIPTS.items():
            print(f"[{name}] clients={clients}")
            r = run_pgbench(script, clients)
            print(r["cmd"]) 
            print(f"tps={r['tps']} processed={r['processed']} wall={r['wall']:.2f}s rc={r['rc']}")
            results[name].append((clients, r["tps"], r["processed"], r["wall"]))

    # Plot
    plt.figure(figsize=(10,5))
    for name, series in results.items():
        clients = [c for c, *_ in series]
        tps = [t for _, t, *_ in series]
        plt.plot(clients, tps, marker='o', label=name)
    plt.xlabel("Number of clients")
    plt.ylabel("TPS")
    plt.title("Direct vs Enqueue (random users)")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig("compare_direct_vs_enqueue_tps.png")

if __name__ == "__main__":
    main()
