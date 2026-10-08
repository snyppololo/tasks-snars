"""
In the mathematical field of graph theory, a complete graph is a simple
undirected graph in which every pair of distinct vertices is connected by a unique edge.
"""

import numpy as np
import matplotlib.pyplot as plt
from itertools import combinations

n = 7  # number of nodes

# Position of nodes on the circle, first node at the top, going clockwise
angles = np.pi / 2 - np.linspace(0, 2 * np.pi, n, endpoint=False) #Returns num evenly spaced samples, calculated over the interval
pos = np.column_stack((np.cos(angles), np.sin(angles)))  # pos shape is (n, 2)

fig, ax = plt.subplots(figsize=(6, 6))

# Edges: one line for each couple (i,j)
for i, j in combinations(range(n), 2): #combinations returns all combinations (couples) possible from the n nodes
    ax.plot(*zip(pos[i], pos[j]), color="gray", linewidth=1, zorder=1)

"""
What zip does:
a = [x_i, y_i]
b = [x_j, y_j]

list(zip(a, b))
Result: [(x_i, x_j), (y_i, y_j)]
"""

# Nodes
ax.scatter(pos[:, 0], pos[:, 1], s=500, color="tab:blue",
           edgecolor="black", zorder=2)

# Nodes labels
for k, (x, y) in enumerate(pos):
    ax.text(x, y, str(k+1), ha="center", va="center",
            color="white", fontsize=12, fontweight="bold", zorder=3)

ax.set_aspect("equal")
ax.axis("off")
ax.set_title(f"Complete graph K{n}")
plt.show()