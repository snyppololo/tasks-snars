import networkx as nx
from helper10 import P_TELEPORT, assign_node_to_unique_module
from helper10 import compute_ergodic_node_visit_frequencies, compute_exit_probabilities
from helper10 import compute_description_length, heat_bath_simulated_annealing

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
