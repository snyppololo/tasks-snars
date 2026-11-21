import random

import numpy as np

from helper5 import get_node_degrees

def build_ba_graph(m0: int, m: int, t=500, history=True):
    # We start with m0 nodes, the links between which are chosen arbitrarily, as long as each node has at least
    # one link
    nodes = [i for i in range(m0)]
    degrees = [0] * m0

    # I first create an edge for each of the nodes, to be sure that minimum degree is 1
    edges = set()
    for i in range(m0):
        u = i
        v = (i + 1) % m0
        edge = (min(u, v), max(u, v))
        if edge not in edges:
            edges.add(edge)
            degrees[u] += 1
            degrees[v] += 1


    graph_evolution = {0: (nodes.copy(), edges.copy())}  #timestep -> nodes, edges

    # now I start the process of adding a new node at each timestep
    for i in range(t):
        degrees_np = np.array(degrees)

        # The probability Π(k) that a link of the new node connects to node i depends on the degree k_i as Π(ki)=ki/∑jkj
        probabilities = degrees_np / degrees_np.sum()
        targets = np.random.choice(nodes, size=m, replace=False, p=probabilities)

        # add new node
        new_node = nodes[-1] + 1  # just new index
        nodes.append(new_node)
        degrees.append(m)

        # add newly generated edges
        for target in targets:
            new_edge = (min(new_node, int(target)), max(new_node, int(target)))
            edges.add(new_edge)
            degrees[target] += 1
        if history:
            graph_evolution[i+1] = (nodes.copy(), edges.copy())

    return nodes, edges, graph_evolution