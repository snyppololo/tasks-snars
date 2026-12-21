import re
import time

import networkx as nx
import pandas as pd
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

from competition_helper import load_csv_graph, compute_ergodic_node_visit_frequencies, greedy_search, \
    precompute_flow_data, module_exit_prob, xlogx, get_labels_from_communities, heat_bath_simulated_annealing

DATA_DIR = "competition_test_set"  # adjust path if needed
FILES = [
    "D1-K=2.csv",
    "D1-UNC.csv",
    "D2-K=7.csv",
    "D2-UNC.csv",
    "D3-K=12.csv",
    "D3-UNC.csv",
]

T_STARTS = [0.05, 0.08, 0.1]
COOLING_RATES = [0.95, 0.90]
T_END = 1e-3
BASELINE = (0.05, 0.95)
SEEDS = [42, 0, 1, 2, 3]

def extract_k(filename: str) -> int | None:
    match = re.search(r"K\s*=\s*(\d+)", filename)
    return int(match.group(1)) if match else None

def count_sweeps(t_start, t_end, cooling_rate):
    t = t_start
    steps = 0
    while t > t_end:
        t *= cooling_rate
        steps += 1
    return steps


def compute_exact_L(partitioning, frequencies, flow_data):
    out_flows, _, tel_coeff, node_entropy = flow_data
    n = len(frequencies)
    node_to_mod = {}
    for mod, nodes in partitioning.items():
        for u in nodes:
            node_to_mod[u] = mod

    q_tot = 0.0
    q_log_q_sum = 0.0
    within_sum = 0.0

    for mod, nodes in partitioning.items():
        if not nodes:
            continue
        mod_size = len(nodes)
        mod_p = sum(float(frequencies[u]) for u in nodes)
        mod_tp = sum(float(tel_coeff[u]) for u in nodes)
        q_edge = 0.0
        for u in nodes:
            for v, f in out_flows[u]:
                if node_to_mod[v] != mod:
                    q_edge += f

        q_m = module_exit_prob(mod_size, mod_tp, q_edge, n)
        q_tot += q_m
        q_log_q_sum += xlogx(q_m)
        within_sum += xlogx(q_m + mod_p)

    return xlogx(q_tot) - 2.0 * q_log_q_sum + node_entropy + within_sum


sweep_map = {
    (t_start, rate): count_sweeps(t_start, T_END, rate)
    for t_start in T_STARTS
    for rate in COOLING_RATES
}

rows = []

for filename in FILES:
    G = load_csv_graph(f"{DATA_DIR}/{filename}")
    G = nx.convert_node_labels_to_integers(G)

    target_k = extract_k(filename)
    q, W_norm = compute_ergodic_node_visit_frequencies(G)
    flow_data = precompute_flow_data(G, q, W_norm)
    initial, _ = greedy_search(G, q, W_norm, flow_data=flow_data, target_k=target_k)
    greedy_L = compute_exact_L(initial, q, flow_data)

    for seed in SEEDS:
        base_L = None

        for t_start in T_STARTS:
            for rate in COOLING_RATES:
                t0 = time.perf_counter()
                part, _ = heat_bath_simulated_annealing(
                    G,
                    q,
                    W_norm,
                    initial,
                    flow_data=flow_data,
                    fixed_k=(target_k is not None),
                    t_start=t_start,
                    t_end=T_END,
                    cooling_rate=rate,
                    seed=seed,
                )
                sa_time = time.perf_counter() - t0
                exact_L = compute_exact_L(part, q, flow_data)

                if (t_start, rate) == BASELINE:
                    base_L = exact_L

                rows.append({
                    "file_name": filename,
                    "seed": seed,
                    "t_start": t_start,
                    "cooling_rate": rate,
                    "sweeps": sweep_map[(t_start, rate)],
                    "sa_time": sa_time,
                    "L": exact_L,
                    "delta_L_vs_base": exact_L - base_L,
                    "delta_L_vs_greedy": exact_L - greedy_L,
                    "n_comm": len(part),
                })

df = pd.DataFrame(rows)

summary = df.groupby(["file_name", "t_start", "cooling_rate"], as_index=False).agg(
    sweeps=("sweeps", "first"),
    sa_time_s=("sa_time", "mean"),
    L_mean=("L", "mean"),
    L_min=("L", "min"),
    L_std=("L", "std"),
    delta_vs_base=("delta_L_vs_base", "mean"),
    delta_vs_greedy=("delta_L_vs_greedy", "mean"),
    n_comm_mean=("n_comm", "mean"),
)

# global summary sorted from fastest to slowest
global_summary = (
    summary.groupby(["t_start", "cooling_rate"], as_index=False)
    .agg(
        sweeps=("sweeps", "first"),
        total_sa_time_s=("sa_time_s", "sum"),
        mean_delta_vs_base=("delta_vs_base", "mean"),
        worst_delta_vs_base=("delta_vs_base", "max"),
    )
    .sort_values("total_sa_time_s")
)

print("Global summary (delta = L - baseline L, <= 0 means no loss):")
print(
    global_summary.to_string(
        index=False,
        float_format=lambda x: f"{x:.5f}",
    )
)

# per dataset delta pivot sorted by total time
pivot = summary.pivot(
    index=["t_start", "cooling_rate"],
    columns="file_name",
    values="delta_vs_base",
)
indexed_global = global_summary.set_index(["t_start", "cooling_rate"])
pivot["sweeps"] = indexed_global["sweeps"]
pivot["total_sa_time_s"] = indexed_global["total_sa_time_s"]
pivot = pivot.sort_values("total_sa_time_s")

print("\nMean delta_L vs (0.05, 0.95) per dataset:")
print(pivot.to_string(float_format=lambda x: f"{x:.5f}"))

with open("summary_fixed_k.txt", "w") as f:
    f.write(pivot.to_string(float_format=lambda x: f"{x:.5f}"))