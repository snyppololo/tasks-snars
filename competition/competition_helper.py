"""
Starting point: infomap algorithm for community detection
Optimization 1: precompute exit probabilities once using two helper functions: precompute_flow_data and module_exit_prob
                instead of recomputing at each step of greedy search and simulated annealing
Optimization 2: tune parameters depending on whether the target number of communities is known a priori or not (parameter tuning done with experiments)
Optimization 3: let simulated annealing move freely even if it has already reached the target number of communities, but save the best result only if it respects
                the target number of communities
"""

import math
import random
import re
from itertools import combinations
from typing import List, Tuple, Optional

import networkx as nx
import numpy as np
import pandas as pd

P_TELEPORT = 0.15
TIMESTEPS = 2000 #very big, will probably converge earlier
EPSILON = 1e-12 #if difference of q_t+1 and q_t < epsilon -> we reached convergence

# Known K (K=*) track (Simulated annealing)
T_START_KNOWN_K = 0.05
COOLING_RATE_KNOWN_K = 0.95

# Unknown K (UNC) track (Simulated annealing)
T_START_UNC = 0.005
COOLING_RATE_UNC = 0.85

T_END = 1e-3 #ending temperature for simulated annealing
SEED = 42 #for randomness

def extract_k(filename: str) -> int | None:
    match = re.search(r"K\s*=\s*(\d+)", filename)
    return int(match.group(1)) if match else None

def compute_ergodic_node_visit_frequencies(G: nx.Graph, p_teleport=P_TELEPORT) -> Tuple[np.ndarray, np.ndarray]:
    n_nodes = G.number_of_nodes()
    if n_nodes == 0:
        return np.array([]), np.empty((0, 0))

    q = np.array([1/n_nodes]*n_nodes)

    #get adjacency matrix with weights if available
    nodes = list(G.nodes())
    A = nx.to_numpy_array(G, nodelist=nodes, weight="weight", dtype=float)

    # compute sum of outgoing weights for each node (sum{w_alpha_beta})
    W_norm = A.copy()
    row_sums = W_norm.sum(axis=1)

    # With the remaining probability τ, or with probability 1 if the node does not have any outlinks,
    # the random surfer “teleports” with uniform probability to a random node anywhere in the system.

    # divide every row from the original matrix by its sum (or update with uniform probability to teleport)
    for i in range(len(W_norm)):
        if row_sums[i] != 0:
            W_norm[i] = W_norm[i] / row_sums[i]
        else:
            W_norm[i] = 1.0 / n_nodes

    for step in range(TIMESTEPS):
        # compute expected value for following an edge and randomly teleporting (otherwise we do not have a node distribution)
        q_next = (1.0 - p_teleport) * (q @ W_norm) + (p_teleport / n_nodes)

        # Stop early once the probabilities stop changing
        if np.abs(q_next - q).sum() < EPSILON:
            q = q_next
            #print(f"Power method iteration converged in {step+1} steps")
            break

        q=q_next

    return q, W_norm

def assign_node_to_unique_module(nodes: List):
    return {i:[nodes[i]] for i in range(len(nodes))} # module -> list(nodes))

def precompute_flow_data(G: nx.Graph, frequencies: np.ndarray, W_norm: np.ndarray, p_teleport: float = P_TELEPORT):
    """Run ONCE before greedy_search or simulated annealing."""
    # Idea: the graph doesn't change, the only thing that changes is which community the nodes belong to, so we precompute everything that doesn't depend on communities
    n = len(frequencies)
    out_flows = [[] for _ in range(n)] # "outbound traffic" for every edge
    in_flows = [[] for _ in range(n)] # "inbound traffic" for every edge
    tp_coeffs = np.zeros(n, dtype=float) # teleport rate for every edge, based only on its visit frequency and outgoing edges, doesn't depend on community

    for u in range(n):
        row_sum = W_norm[u].sum()
        if row_sum > 0:
            tp_coeffs[u] = p_teleport * frequencies[u] / n
            for v in G.neighbors(u):
                f = (1.0 - p_teleport) * frequencies[u] * W_norm[u, v] #probability per step that the random walker is at u, doesn't teleport and takes the edge (u,v)
                if f > 0:
                    out_flows[u].append((v, f))
                    in_flows[v].append((u, f))
        else:
            tp_coeffs[u] = frequencies[u] / n

    node_entropy = -sum(xlogx(p) for p in frequencies)
    return out_flows, in_flows, tp_coeffs, node_entropy


def module_exit_prob(mod_size: int, mod_tel: float, mod_q_edge: float, n_nodes: int) -> float:
    """O(1) exit probability for a single module."""
    return mod_tel * (n_nodes - mod_size) + mod_q_edge

def xlogx(x):
    if x == 0:
        return 0.0
    return x * math.log2(x)

def compute_description_length(frequencies: np.ndarray, partitioning: dict[int, List[int]], exit_probs: dict[int, float]):
    """
    Returns description length L(M), which is the average number of bits per step that it takes to describe
    an infinite random walk on a network partitioned according to {partitioning}
    """
    q_exit_tot = sum(exit_probs.values())
    movements_between = xlogx(q_exit_tot) #movements between modules contribution to the description length

    p_within_tot = 0
    for module, q_exit in exit_probs.items():
        module_nodes = partitioning[module]
        p_within_module = q_exit + np.sum(frequencies[module_nodes])
        p_within_tot += xlogx(p_within_module)
    movements_within = -sum(xlogx(p) for p in frequencies) + p_within_tot

    middle_term = 0
    for module, q_exit in exit_probs.items():
        middle_term += xlogx(q_exit)

    res = movements_between -2*middle_term + movements_within
    return res

def heat_bath_simulated_annealing(
    G: nx.Graph,
    frequencies: np.ndarray,
    W_norm: np.ndarray,
    initial_partitioning: dict[int, list[int]],
    flow_data=None,
    target_k: Optional[int] = None,
    p_teleport: float = P_TELEPORT,
    t_start: float = T_START_UNC,
    t_end: float = T_END,
    cooling_rate: float = COOLING_RATE_UNC,
    seed: int | None = SEED,
) -> tuple[dict[int, list[int]], float]:

    rng = random.Random(seed)
    n_nodes = len(frequencies)
    if flow_data is None:
        flow_data = precompute_flow_data(G, frequencies, W_norm, p_teleport)
    out_flows, in_flows, tel_coeff, node_entropy = flow_data

    # Build flat node to module list and collect active modules
    node_to_mod = [0] * n_nodes
    active_mods: dict[int, list[int]] = {}
    for mod, nodes in initial_partitioning.items():
        if len(nodes) > 0:
            active_mods[mod] = nodes
            for u in nodes:
                node_to_mod[u] = mod

    # Initialize cached module statistics
    mod_size: dict[int, int] = {}
    mod_p: dict[int, float] = {}
    mod_tp: dict[int, float] = {}
    mod_q_edge: dict[int, float] = {}
    mod_q: dict[int, float] = {}

    for mod, nodes in active_mods.items():
        mod_size[mod] = len(nodes)
        mod_p[mod] = sum(float(frequencies[u]) for u in nodes)
        mod_tp[mod] = sum(float(tel_coeff[u]) for u in nodes)
        q_edge = 0.0
        for u in nodes:
            for v, f in out_flows[u]:
                if node_to_mod[v] != mod:
                    q_edge += f
        mod_q_edge[mod] = q_edge
        mod_q[mod] = module_exit_prob(mod_size[mod], mod_tp[mod], q_edge, n_nodes)

    q_tot = sum(mod_q.values())
    q_log_q_sum = sum(xlogx(q) for q in mod_q.values())
    within_sum = sum(xlogx(mod_q[m] + mod_p[m]) for m in mod_q)
    current_L = xlogx(q_tot) - 2.0 * q_log_q_sum + node_entropy + within_sum

    best_node_to_mod = list(node_to_mod)
    best_L = current_L
    next_mod_id = max(active_mods.keys(), default=-1) + 1

    nodes_order = list(range(n_nodes))
    T = t_start

    while T > t_end:
        rng.shuffle(nodes_order)
        for alpha in nodes_order:
            old_mod = node_to_mod[alpha]
            alpha_p = float(frequencies[alpha])
            alpha_tp = float(tel_coeff[alpha])

            # Sum outgoing and incoming edge flows grouped by neighbor module
            out_to_mod: dict[int, float] = {}
            in_from_mod: dict[int, float] = {}
            alpha_out_tot = 0.0

            for v, f in out_flows[alpha]:
                if v != alpha:
                    alpha_out_tot += f
                    m = node_to_mod[v]
                    out_to_mod[m] = out_to_mod.get(m, 0.0) + f

            for u, f in in_flows[alpha]:
                if u != alpha:
                    m = node_to_mod[u]
                    in_from_mod[m] = in_from_mod.get(m, 0.0) + f

            # Candidate modules include current module, neighbor modules, and one empty module
            candidate_mods = {old_mod}
            candidate_mods.update(out_to_mod.keys())
            candidate_mods.update(in_from_mod.keys())

            old_size = mod_size[old_mod]
            old_p = mod_p[old_mod]
            old_tp = mod_tp[old_mod]
            old_q_edge = mod_q_edge[old_mod]
            old_q = mod_q[old_mod]

            if old_size > 1:
                empty_mod = next_mod_id
                candidate_mods.add(empty_mod)
            else:
                empty_mod = None

            # Remove alpha from old module and update base global sums
            base_q_tot = q_tot - old_q
            base_q_log_q = q_log_q_sum - xlogx(old_q)
            base_within = within_sum - xlogx(old_q + old_p)

            if old_size > 1:
                rem_size = old_size - 1
                rem_p = max(0.0, old_p - alpha_p)
                rem_tp = max(0.0, old_tp - alpha_tp)
                rem_q_edge = max(
                    0.0,
                    old_q_edge
                    - (alpha_out_tot - out_to_mod.get(old_mod, 0.0))
                    + in_from_mod.get(old_mod, 0.0),
                )
                rem_q = module_exit_prob(rem_size, rem_tp, rem_q_edge, n_nodes)

                mod_size[old_mod] = rem_size
                mod_p[old_mod] = rem_p
                mod_tp[old_mod] = rem_tp
                mod_q_edge[old_mod] = rem_q_edge
                mod_q[old_mod] = rem_q

                base_q_tot += rem_q
                base_q_log_q += xlogx(rem_q)
                base_within += xlogx(rem_q + rem_p)
            else:
                del mod_size[old_mod], mod_p[old_mod], mod_tp[old_mod], mod_q_edge[old_mod], mod_q[old_mod]

            # Evaluate inserting alpha into each candidate module
            candidates = list(candidate_mods)
            lengths: list[float] = []
            cand_results = []

            for cand in candidates:
                c_size = mod_size.get(cand, 0)
                c_p = mod_p.get(cand, 0.0)
                c_tp = mod_tp.get(cand, 0.0)
                c_q_edge = mod_q_edge.get(cand, 0.0)
                c_q = mod_q.get(cand, 0.0)

                new_size = c_size + 1
                new_p = c_p + alpha_p
                new_tp = c_tp + alpha_tp
                new_q_edge = max(
                    0.0,
                    c_q_edge + (alpha_out_tot - out_to_mod.get(cand, 0.0)) - in_from_mod.get(cand, 0.0),
                )
                new_q = module_exit_prob(new_size, new_tp, new_q_edge, n_nodes)

                new_q_tot = max(0.0, base_q_tot - c_q + new_q)
                new_q_log_q = base_q_log_q - xlogx(c_q) + xlogx(new_q)
                new_within = base_within - xlogx(c_q + c_p) + xlogx(new_q + new_p)
                new_L = xlogx(new_q_tot) - 2.0 * new_q_log_q + node_entropy + new_within

                lengths.append(new_L)
                cand_results.append(
                    (new_L, (new_size, new_p, new_tp, new_q_edge, new_q), (new_q_tot, new_q_log_q, new_within))
                )

            # Heat bath sampling with numerical stability
            min_L = min(lengths)
            weights = [math.exp(-(L_val - min_L) / T) for L_val in lengths]
            chosen_idx = rng.choices(range(len(candidates)), weights=weights, k=1)[0]
            chosen_mod = candidates[chosen_idx]
            chosen_L, chosen_mod_stats, chosen_globals = cand_results[chosen_idx]

            # Commit chosen module
            mod_size[chosen_mod], mod_p[chosen_mod], mod_tp[chosen_mod], mod_q_edge[chosen_mod], mod_q[chosen_mod] = chosen_mod_stats
            q_tot, q_log_q_sum, within_sum = chosen_globals
            current_L = chosen_L
            node_to_mod[alpha] = chosen_mod
            if chosen_mod == empty_mod:
                next_mod_id += 1

            if target_k is None:
                # Unconstrained mode: track best overall L
                if chosen_L < best_L:
                    best_L = chosen_L
                    best_node_to_mod = list(node_to_mod)
            elif len(mod_size) == target_k and chosen_L < best_L:
                # Free-moving SA that only saves snapshots with exact K communities
                best_L = chosen_L
                best_node_to_mod = list(node_to_mod)

        T *= cooling_rate

    best_partitioning: dict[int, list[int]] = {}
    for u, mod in enumerate(best_node_to_mod):
        best_partitioning.setdefault(mod, []).append(u)

    return best_partitioning, round(best_L, 2)

def _rewire_pair_flow(pair_flow, a, b):
    """When merging module b into module a, module b is deleted, so any remaining entries in pair_flow that still mention b are now invalid"""
    updates = []
    for (x, y), flow in list(pair_flow.items()):
        if x == b or y == b:
            other = y if x == b else x
            del pair_flow[(x, y)]
            updates.append(((min(a, other), max(a, other)), flow))
    for key, flow in updates:
        pair_flow[key] = pair_flow.get(key, 0.0) + flow


def greedy_search(G, frequencies, W_norm, flow_data = None, p_teleport=P_TELEPORT, target_k = None):
    n = len(frequencies)
    if flow_data is None:
        flow_data = precompute_flow_data(G, frequencies, W_norm, p_teleport)
    out_flows, _, tel_coeff, node_entropy = flow_data

    stop_k = 1 if target_k is None else max(1, target_k)

    # Initial state: one node per module
    groups = {i: [i] for i in range(n)}
    mod_size = {i: 1 for i in range(n)} # how many nodes are in module m
    mod_p = {i: float(frequencies[i]) for i in range(n)} # sum of visit frequencies of the nodes for each module
    mod_tp = {i: float(tel_coeff[i]) for i in range(n)} # sum of teleport probabilities of the nodes for each module
    mod_q_edge = {i: sum(f for v, f in out_flows[i] if v != i) for i in range(n)} # exit probability from module m with edges (no tp)

    # Track directed edge flow between distinct modules: pair_flow[(a, b)] with a < b stores F(a->b) + F(b->a)
    pair_flow: dict[tuple[int, int], float] = {}
    for u in range(n):
        for v, f in out_flows[u]:
            if u != v:
                key = (min(u, v), max(u, v))
                pair_flow[key] = pair_flow.get(key, 0.0) + f

    mod_q = {i: module_exit_prob(mod_size[i], mod_tp[i], mod_q_edge[i], n) for i in range(n)} # exit probability from module m (edges + tp)
    q_tot = sum(mod_q.values())
    q_log_q_sum = sum(xlogx(q) for q in mod_q.values())
    within_sum = sum(xlogx(mod_q[i] + mod_p[i]) for i in range(n))

    current_L = xlogx(q_tot) - 2.0 * q_log_q_sum + node_entropy + within_sum

    while len(groups) > stop_k:
        if pair_flow:
            candidates = pair_flow.items()
        elif target_k is not None:
            # Handle disconnected components when merging down to target_k
            active_ids = list(groups.keys())
            candidates = [((a, b), 0.0) for a, b in combinations(active_ids, 2)]
        else:
            break

        best_L = math.inf if target_k is not None else current_L
        best_pair = None

        for (a, b), f_ab in candidates:
            # Compute delta for merging a and b in O(1)
            qa, qb = mod_q[a], mod_q[b]
            pa, pb = mod_p[a], mod_p[b]

            new_size = mod_size[a] + mod_size[b]
            new_tp = mod_tp[a] + mod_tp[b]
            new_q_edge = max(0.0, mod_q_edge[a] + mod_q_edge[b] - f_ab)
            new_q = module_exit_prob(new_size, new_tp, new_q_edge, n)
            new_p = pa + pb

            cand_q_tot = max(0.0, q_tot - qa - qb + new_q)
            cand_q_log_q = q_log_q_sum - xlogx(qa) - xlogx(qb) + xlogx(new_q)
            cand_within = within_sum - xlogx(qa + pa) - xlogx(qb + pb) + xlogx(new_q + new_p)

            cand_L = xlogx(cand_q_tot) - 2.0 * cand_q_log_q + node_entropy + cand_within
            if cand_L < best_L:
                best_L = cand_L
                best_pair = (a, b)

        if best_pair is None:
            break

        a, b = best_pair
        # Commit merge b -> a
        f_ab = pair_flow.pop((a, b), 0.0)
        qa, qb = mod_q[a], mod_q[b]
        pa, pb = mod_p[a], mod_p[b]

        mod_size[a] += mod_size[b]
        mod_tp[a] += mod_tp[b]
        mod_p[a] += mod_p[b]
        mod_q_edge[a] = max(0.0, mod_q_edge[a] + mod_q_edge[b] - f_ab)
        mod_q[a] = module_exit_prob(mod_size[a], mod_tp[a], mod_q_edge[a], n)

        q_tot = max(0.0, q_tot - qa - qb + mod_q[a])
        q_log_q_sum = q_log_q_sum - xlogx(qa) - xlogx(qb) + xlogx(mod_q[a])
        within_sum = within_sum - xlogx(qa + pa) - xlogx(qb + pb) + xlogx(mod_q[a] + mod_p[a])
        current_L = best_L

        groups[a].extend(groups[b])
        del groups[b], mod_size[b], mod_tp[b], mod_p[b], mod_q_edge[b], mod_q[b]

        # Rewire pair_flow keys referencing b to reference a
        _rewire_pair_flow(pair_flow, a, b)

    return groups, current_L

def my_community_detection(G: nx.Graph, target_k: Optional[int] = None):
    original_nodes = list(G.nodes())
    G = nx.convert_node_labels_to_integers(G)
    q, W_norm = compute_ergodic_node_visit_frequencies(G)
    flow_data = precompute_flow_data(G, q, W_norm)

    if target_k is not None:
        t_start = T_START_KNOWN_K
        cooling_rate = COOLING_RATE_KNOWN_K
    else:
        t_start = T_START_UNC
        cooling_rate = COOLING_RATE_UNC

    initial, greedy_L = greedy_search(G, q, W_norm, flow_data, target_k=target_k)
    best_partitioning, best_L = heat_bath_simulated_annealing(
        G,
        q,
        W_norm,
        initial,
        flow_data,
        t_start=t_start,
        t_end=T_END,
        cooling_rate=cooling_rate,
        target_k=target_k
    )
    # Remap integer node IDs back to original graph labels
    for module, members in best_partitioning.items():
        best_partitioning[module] = [original_nodes[node] for node in members]

    return best_partitioning, best_L

def load_csv_graph(path):
    adj = pd.read_csv(path, header=None).to_numpy()
    return nx.from_numpy_array(adj)

def get_labels_from_communities(communities):
    """Converts {cluster_id: [node_ids]} to sorted 'vertex, community' (1-index based)"""
    node_to_community = {}
    start_cluster = 1
    vertex_offset = 1

    new_cluster_id = start_cluster

    for nodes in communities.values():
        for node in nodes:
            node_to_community[node + vertex_offset] = new_cluster_id
        new_cluster_id += 1
    return np.array([node_to_community[i] for i in range(1, len(node_to_community)+1)], dtype=int)