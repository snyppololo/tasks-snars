"""
We use a random walk as a proxy for the information flow, because a random walk uses all of the information in the network representation and nothing more.
Thus it provides a default mechanism for generating a dynamics from a network diagram alone.
Taking this approach, we develop an efficient code to describe a random walk on a network. We thereby show that finding community structure in networks
is equivalent to solving a coding problem.

Useful maps assign unique names to important structures. Thus we seek a way of describing or encoding the random walk in which important structures
indeed retain unique names.

Huffman codes save space by assigning short codewords to common events or objects, and long codewords to rare ones.

L(M), which is the description length of partition M, has to be minimized

tau = teleportation probability = 0.15
"""

import math
import random
from typing import List, Tuple

import networkx as nx
import numpy as np
import pandas as pd

P_TELEPORT = 0.15
TIMESTEPS = 2000 #very big, will probably converge earlier
EPSILON = 1e-12 #if difference of q_t+1 and q_t < epsilon -> we reached convergence
T_START = 0.05 #starting temperature for simulated annealing
T_END = 1e-4 #ending temperature for simulated annealing
COOLING_RATE = 0.95 #cooling rate for simulated annealing
SEED = 42 #for randomness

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
            print(f"Power method iteration converged in {step+1} steps")
            break

        q=q_next

    return q, W_norm

def assign_node_to_unique_module(nodes: List):
    return {i:[nodes[i]] for i in range(len(nodes))} # module -> list(nodes))

def compute_exit_probabilities(G: nx.Graph, frequencies, partitioning: dict[int, List[int]], W_norm, p_teleport = P_TELEPORT) -> dict[int, float]:
    """Returns a dict[int, float] with module_id -> exit_probability"""
    exit_probs: dict[int, float] = {} # module_id -> exit_probability
    n_nodes = len(frequencies)
    if n_nodes <= 1:
        return {module: 0.0 for module in partitioning}

    for module, nodes in partitioning.items():
        module_set = set(partitioning[module])
        q_exit_teleport = 0
        q_exit_edge = 0

        for alpha in nodes:
            n_nodes_module = len(nodes)
            neighbors = list(G.neighbors(alpha))
            out_weight = sum(G[alpha][beta].get("weight", 1) for beta in neighbors)
            if out_weight > 0:
                q_exit_teleport += p_teleport * ((n_nodes - n_nodes_module) / n_nodes) * frequencies[alpha]
                sum_pw = 0
                for beta in neighbors:
                    if beta not in module_set:
                        sum_pw += frequencies[alpha] * W_norm[alpha, beta]
                q_exit_edge += (1.0 - p_teleport) * sum_pw
            else:
                q_exit_teleport += 1.0 * ((n_nodes - n_nodes_module) / n_nodes) * frequencies[alpha]

        q_exit = q_exit_teleport + q_exit_edge
        exit_probs[module] = q_exit

    return exit_probs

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
    p_teleport: float = P_TELEPORT,
    t_start: float = T_START,
    t_end: float = T_END,
    cooling_rate: float = COOLING_RATE,
    seed: int | None = SEED,
) -> tuple[dict[int, list[int]], float]:

    rng = random.Random(seed)
    n_nodes = len(frequencies)

    # Copy initial partition and create map node -> module
    partitioning: dict[int, list[int]] = {
        mod: list(nodes) for mod, nodes in initial_partitioning.items() if len(nodes) > 0
    }
    node_to_mod: dict[int, int] = {}
    for mod, nodes in partitioning.items():
        for u in nodes:
            node_to_mod[u] = mod

    exit_probs = compute_exit_probabilities(G, frequencies, partitioning, W_norm, p_teleport)
    current_L = compute_description_length(frequencies, partitioning, exit_probs)

    best_partitioning = {mod: list(nodes) for mod, nodes in partitioning.items()}
    best_L = current_L

    # Precompute undirected/directed neighbors for candidate module lookup
    all_neighbors: dict[int, set[int]] = {u: set(G.neighbors(u)) for u in range(n_nodes)}
    if G.is_directed():
        for u in range(n_nodes):
            all_neighbors[u].update(G.predecessors(u))

    nodes_order = list(range(n_nodes))
    T = t_start

    while T > t_end:
        rng.shuffle(nodes_order)

        for alpha in nodes_order:
            old_mod = node_to_mod[alpha]

            # Candidate modules: current module + neighbor modules + 1 empty module
            candidate_mods = {old_mod}
            for nbr in all_neighbors[alpha]:
                candidate_mods.add(node_to_mod[nbr])

            # Add an empty module ID only if alpha is not already alone in old_mod
            empty_mod = max(partitioning.keys(), default=-1) + 1
            if len(partitioning[old_mod]) > 1:
                candidate_mods.add(empty_mod)

            candidates = list(candidate_mods)
            lengths: list[float] = [] # list of description lengths by changing assignment of node alpha

            # Temporarily remove alpha from old_mod
            partitioning[old_mod].remove(alpha)
            if len(partitioning[old_mod]) == 0:
                del partitioning[old_mod]

            # Evaluate L(M) for placing alpha in each candidate module
            for cand in candidates:
                partitioning.setdefault(cand, []).append(alpha)
                cand_exit = compute_exit_probabilities(
                    G, frequencies, partitioning, W_norm, p_teleport
                )
                lengths.append(compute_description_length(frequencies, partitioning, cand_exit))

                # Undo temporary placement
                partitioning[cand].pop()
                if len(partitioning[cand]) == 0:
                    del partitioning[cand]

            # Heat-bath sampling with log-sum-exp numerical stability
            min_L = min(lengths)
            weights = [math.exp(-(L_val - min_L) / T) for L_val in lengths]
            chosen_mod = rng.choices(candidates, weights=weights, k=1)[0]

            # Commit chosen module
            partitioning.setdefault(chosen_mod, []).append(alpha)
            node_to_mod[alpha] = chosen_mod

            chosen_L = lengths[candidates.index(chosen_mod)]
            if chosen_L < best_L:
                best_L = chosen_L
                best_partitioning = {mod: list(nodes) for mod, nodes in partitioning.items()}

        T *= cooling_rate

    return best_partitioning, round(best_L,2)

def greedy_search(G, frequencies, W_norm, p_teleport=P_TELEPORT):
    nodes = list(G.nodes())
    groups = assign_node_to_unique_module(nodes)
    exits = compute_exit_probabilities(G, frequencies, groups, W_norm, p_teleport)
    length = compute_description_length(frequencies, groups, exits)

    while len(groups) > 1:
        # dict for node (key) -> community (value), while groups is dict for community (key) -> list of nodes (value)
        membership = {}
        for module, nodes in groups.items():
            for node in nodes:
                membership[node] = module

        pairs = set()
        for u, v in G.edges():
            a = membership[u]
            b = membership[v]
            if a != b:
                pairs.add((min(a, b), max(a, b)))

        best_length = length
        best_pair = None
        for a, b in sorted(pairs):
            merged = groups[a] + groups[b]
            trial_groups = groups.copy()
            trial_groups[a] = merged
            del trial_groups[b]

            trial_exits = compute_exit_probabilities(G, frequencies, trial_groups, W_norm, p_teleport)
            trial_length = compute_description_length(frequencies, trial_groups, trial_exits)

            if trial_length < best_length:
                best_length = trial_length
                best_pair = (a, b)

        if best_pair is None:
            break

        a, b = best_pair
        groups[a] = groups[a] + groups[b]
        del groups[b]
        length = best_length

    return groups, length

def my_community_detection(G: nx.Graph):
    original_nodes = list(G.nodes())
    G = nx.convert_node_labels_to_integers(G)
    q, W_norm = compute_ergodic_node_visit_frequencies(G)
    initial, _ = greedy_search(G, q, W_norm)

    best_partitioning, _ = heat_bath_simulated_annealing(G, q, W_norm, initial)
    exits = compute_exit_probabilities(G, q, best_partitioning, W_norm)
    best_L = compute_description_length(q, best_partitioning, exits)

    for module, members in best_partitioning.items():
        original_members = []
        for node in members:
            original_members.append(original_nodes[node])
        best_partitioning[module] = original_members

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