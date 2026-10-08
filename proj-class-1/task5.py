import random
from itertools import permutations

import numpy as np
import matplotlib.pyplot as plt


def is_far_enough(candidate, accepted_points, min_dist):
    """Return True if candidate is at least min_dist away from every accepted point."""
    if len(accepted_points) == 0:
        return True
    distances = np.linalg.norm(accepted_points - candidate, axis=1)
    return np.all(distances >= min_dist)

#Generate 7 random points
def random_points(n, min_dist, low=-1.0, high=1.0, max_tries=10_000, seed=None):
    """Return an (n, 2) array of random points, all at least min_dist apart."""
    rng = np.random.default_rng(seed)
    accepted_points = np.empty((0, 2))  # start with zero points

    for _ in range(max_tries):
        if len(accepted_points) == n:
            break

        candidate = rng.uniform(low, high, size=2)

        if is_far_enough(candidate, accepted_points, min_dist):
            accepted_points = np.vstack([accepted_points, candidate])

    if len(accepted_points) < n:
        raise RuntimeError("Could not place all points: reduce n or min_dist, or enlarge the area.")

    return accepted_points

NUM_NODES = 6
SEED=42

node_size = 500                              # scatter size, in points^2
node_radius = np.sqrt(node_size / np.pi)     # approximate radius in points

pos = random_points(n=NUM_NODES, min_dist=0.7, low=-5, high=5, seed=SEED)
print(pos)

#Generate edges (at least 1 edge)
def random_edges(points):
    num_edges = random.randint(1, NUM_NODES * NUM_NODES-1) #directed complete graph has n*(n-1) edges
    num_edges = num_edges // 2 if num_edges > NUM_NODES else num_edges #adjustment to make the graph a bit cleaner
    possible_edges = list(permutations(range(NUM_NODES), 2))
    idx = np.random.choice(len(possible_edges), size=num_edges, replace=False) #replace = False guarantees non-repetition of edges
    edges = [possible_edges[i] for i in idx]
    return edges

edges = random_edges(pos)
print(edges)

#Plot the resulting graph
fig, ax = plt.subplots(figsize=(6, 6))
ax.set_aspect("equal")
ax.axis("off")

# Edges: one line for each couple (i,j)
for i, j in edges:
    # Curve the edge if the reverse edge exists, so the two arrows don't overlap
    rad = 0.2 if (i, j) in edges else 0.0
    ax.annotate(
        "",
        xy=pos[i], xytext=pos[j],
        arrowprops=dict(
            arrowstyle="-|>",  # filled arrow head
            color="gray",
            linewidth=1.2,
            shrinkA=node_radius,  # stop at the source node border
            shrinkB=node_radius,  # stop at the target node border
            connectionstyle=f"arc3,rad={rad}",
        ),
        zorder=1,
    )

#Draw nodes
ax.scatter(pos[:, 0], pos[:, 1], s=node_size, color="tab:blue",
           edgecolor="black", zorder=2)

ax.set_title("Directed graph")
plt.show()