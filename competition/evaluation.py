import numpy as np
import pandas as pd
import networkx as nx
from itertools import combinations
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

from competition_helper import *

FILES = [
    "D1-K=2.csv",
    "D1-UNC.csv",
    "D2-K=7.csv",
    "D2-UNC.csv",
    "D3-K=12.csv",
    "D3-UNC.csv",
]
DATA_DIR = "competition_test_set"
SEEDS = list(range(10))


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


def avg_conductance(G, communities):
    vals = []
    for comm in communities:
        if len(comm) == 0 or len(comm) == G.number_of_nodes():
            continue
        vals.append(nx.conductance(G, comm))
    return float(np.mean(vals)) if vals else 0.0


def part_to_labels(partitioning, n):
    labels = [-1] * n
    for idx, nodes in enumerate(partitioning.values()):
        for u in nodes:
            labels[u] = idx
    return labels


rows = []

for filename in FILES:
    G = load_csv_graph(f"{DATA_DIR}/{filename}")
    G = nx.convert_node_labels_to_integers(G)
    n = G.number_of_nodes()
    target_k = extract_k(filename)

    q, W_norm = compute_ergodic_node_visit_frequencies(G)
    flow_data = precompute_flow_data(G, q, W_norm)

    # Single-module baseline for compression ratio
    L_one_mod = compute_exact_L({0: list(range(n))}, q, flow_data)

    # NetworkX Louvain baseline for cross-check (undirected only)
    louvain_comms = None
    louvain_L = np.nan
    louvain_Q = np.nan
    if not G.is_directed():
        louvain_comms = list(nx.community.louvain_communities(G, weight="weight", seed=42))
        louvain_part = {i: list(c) for i, c in enumerate(louvain_comms)}
        louvain_L = compute_exact_L(louvain_part, q, flow_data)
        louvain_Q = nx.community.modularity(G, louvain_comms, weight="weight")

    seed_Ls = []
    seed_labels = []
    best_part = None
    best_L = float("inf")

    for seed in SEEDS:
        if target_k is not None:
            t_start, cooling_rate = T_START_KNOWN_K, COOLING_RATE_KNOWN_K
        else:
            t_start, cooling_rate = T_START_UNC, COOLING_RATE_UNC

        initial, _ = greedy_search(G, q, W_norm, flow_data=flow_data, target_k=target_k)
        part, _ = heat_bath_simulated_annealing(
            G, q, W_norm, initial, flow_data=flow_data,
            t_start=t_start, t_end=T_END, cooling_rate=cooling_rate,
            target_k=target_k, seed=seed,
        )
        exact_L = compute_exact_L(part, q, flow_data)
        seed_Ls.append(exact_L)
        seed_labels.append(part_to_labels(part, n))

        if exact_L < best_L:
            best_L = exact_L
            best_part = part

    best_comms = [set(nodes) for nodes in best_part.values()]
    sizes = [len(c) for c in best_comms]
    Q_best = nx.community.modularity(G, best_comms, weight="weight") if not G.is_directed() else np.nan
    cond_best = avg_conductance(G, best_comms) if not G.is_directed() else np.nan

    # Pairwise stability across seeds
    aris = [adjusted_rand_score(a, b) for a, b in combinations(seed_labels, 2)]
    best_labels = part_to_labels(best_part, n)
    ari_vs_louvain = np.nan
    nmi_vs_louvain = np.nan
    if louvain_comms is not None:
        lv_labels = part_to_labels({i: list(c) for i, c in enumerate(louvain_comms)}, n)
        ari_vs_louvain = adjusted_rand_score(best_labels, lv_labels)
        nmi_vs_louvain = normalized_mutual_info_score(best_labels, lv_labels)

    rows.append({
        "file_name": filename,
        "target_k": target_k,
        "n_comm": len(best_comms),
        "L_best": best_L,
        "L_mean": float(np.mean(seed_Ls)),
        "L_std": float(np.std(seed_Ls)),
        "compression": 1.0 - best_L / L_one_mod,
        "Q_best": Q_best,
        "cond_best": cond_best,
        "min_sz": min(sizes),
        "max_sz": max(sizes),
        "singletons": sum(1 for s in sizes if s == 1),
        "seed_ari": float(np.mean(aris)),
        "louvain_L": louvain_L,
        "louvain_Q": louvain_Q,
        "ari_vs_lv": ari_vs_louvain,
        "nmi_vs_lv": nmi_vs_louvain,
    })

df_eval = pd.DataFrame(rows)
print(df_eval.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

with open("eval.txt", "w") as file:
    file.write(df_eval.to_string(index=False, float_format=lambda x: f"{x:.4f}"))