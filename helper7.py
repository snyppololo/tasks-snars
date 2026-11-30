import networkx as nx

def compute_giant_component(G: nx.Graph):
    nodes = list(G)
    edges = G.edges
    nodes_sets = {node: {node} for node in nodes} # node -> connected component to which it is connected, at start all nodes are by themselves
    for u,v in edges:
        comp_u = nodes_sets[u]
        comp_v = nodes_sets[v]
        if len(comp_u) < len(comp_v):
            comp_u_copy = comp_u.copy()
            comp_u = comp_v
            comp_v = comp_u_copy
        comp_u.update(comp_v) # grow larger component merging with smaller component
        for node in comp_v: # repoint nodes from the smaller component to the bigger component
            nodes_sets[node] = comp_u

    max_len = 0
    giant_component = set()
    for k,v in nodes_sets.items():
        if len(v) > max_len:
            max_len = len(v)
            giant_component = v

    return giant_component