import random
from collections import Counter
from scipy.stats import binom, poisson
import numpy as np
from typing import List, Tuple
import matplotlib.pyplot as plt

def create_regular_lattice(N, K):
    edges = set()
    for i in range(N):
        for j in range(1, K // 2 + 1):
            target = (i + j) % N
            edges.add((min(i, target), max(i, target)))
    return edges

def get_community_edges(N, p_in, p_out):
    edges = []
    # loop over all node pairs
    for i in range(N - 1):
        for j in range(i + 1, N):
            # compute communities
            comm_i = i // 20
            comm_j = j // 20
            p = p_in if comm_i == comm_j else p_out
            # assign edge with probability p
            if random.random() < p:
                edges.append((i, j))
    return edges

def get_edges_er_gnp(N: int, p: float) -> List[Tuple[int,int]]:
    nodes = [i for i in range(N)]
    edges = []
    for i in range(len(nodes)-1):
        for j in range(i+1, len(nodes)):
            drawn_p = random.random() #draw from uniform distribution
            if drawn_p < p:
                edges.append((i,j)) #append undirected edge
    return edges

def get_adj_matrix(N: int, edges: List[Tuple[int,int]]):
    adj = [[0] * N for _ in range(N)]
    for u,v in edges:
        # undirected so I set to 1 both ways
        adj[u][v] = 1
        adj[v][u] = 1
    return adj

def get_neighbours(adj, node_idx):
    neighbours = []
    for j in range(len(adj[0])):
        if adj[node_idx][j] == 1:
            neighbours.append(j)
    return neighbours

def count_neighbours_links(neighbours, edges):
    if len(neighbours)==0 or len(neighbours)==1:
        return 0
    count = 0
    for u in range(len(neighbours)-1):
        for v in range(u, len(neighbours)):
            if (u,v) in edges:
                count += 1
    return count


def get_degree_distribution(N: int, edges: List[Tuple[int,int]]):
    degrees = get_node_degrees(N, edges)
    counts = Counter(degrees) # counts how many times each vertex degree occurs
    distrib = {k: c/N for k, c in counts.items()}
    return distrib

def get_node_degrees(N, edges):
    degrees = [0]*N
    for u,v in edges:
        degrees[u] += 1
        degrees[v] += 1
    return degrees

def plot_data_vs_bin_poisson(N, p):
    edges = get_edges_er_gnp(N, p)
    deg_distrib = get_degree_distribution(N, edges)

    n = N - 1  # number of possible neighbors
    lam = p * n  # Poisson mean, = binomial mean
    k = np.arange(0, N)

    P_full = [0] * N
    for key, pk in deg_distrib.items():
        P_full[key] = pk

    kmax = 10  # or choose it from the data, see below

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.set_xlim(-0.5, kmax + 0.5)
    ax.set_xticks(np.arange(0, kmax + 1))
    ax.plot(k, binom.pmf(k, n, p), "o-", color="black", label=f"Binomial (n={n}, p={p})")
    ax.plot(k, poisson.pmf(k, lam), "o-", color="green", label=f"Poisson (λ={lam:.2f})")
    ax.plot(k, P_full, "o-", color="blue", label=f"My data (N={N}, p={p})")

    ax.set_xlabel("k")
    ax.set_ylabel("P(k)")
    ax.set_title("Binomial vs Poisson vs Simulation")

    ax.legend()
    plt.show()