"""Generate an Erdos-Renyi G(n,p) graph using NetworkX."""
import networkx as nx

def generate(n, p, seed):
    if n < 2 or not 0 <= p <= 1:
        raise ValueError('ER requires n >= 2 and 0 <= p <= 1.')
    return nx.gnp_random_graph(n=n, p=p, seed=seed, directed=False)
