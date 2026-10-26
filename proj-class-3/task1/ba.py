"""Generate a Barabasi-Albert graph using NetworkX."""
import networkx as nx

def generate(n, m, seed):
    if not 1 <= m < n:
        raise ValueError('BA requires 1 <= m < n.')
    return nx.barabasi_albert_graph(n=n, m=m, seed=seed)
