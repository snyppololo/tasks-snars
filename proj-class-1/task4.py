"""Draw an undirected weighted graph with more than five nodes."""

import numpy as np
import matplotlib.pyplot as plt

n = 6  # number of nodes
vertices = list(range(n))

# Each edge contains (source index, target index, weight)
# Indices start at 0; displayed node labels start at 1
edges = [
    (0, 1, 3),
    (1, 2, 5),
    (2, 3, 2),
    (3, 4, 7),
    (4, 5, 4),
    (5, 0, 6),
    (0, 3, 8),
]

# Position of nodes on the circle, first node at the top, going clockwise
angles = np.pi / 2 - np.linspace(0, 2 * np.pi, n, endpoint=False)
pos = np.column_stack((np.cos(angles), np.sin(angles)))

fig, ax = plt.subplots(figsize=(6, 6))

# Edges and weight labels at their midpoints
for i, j, weight in edges:
    ax.plot(*zip(pos[i], pos[j]), color="gray", linewidth=1, zorder=1)
    x, y = (pos[i] + pos[j]) / 2
    ax.text(x, y, str(weight), ha="center", va="center", zorder=2,
            bbox=dict(facecolor="white", edgecolor="none", pad=3))

# Nodes
ax.scatter(pos[:, 0], pos[:, 1], s=500, color="tab:blue",
           edgecolor="black", zorder=3)

# Nodes labels
for k, (x, y) in enumerate(pos):
    ax.text(x, y, str(k + 1), ha="center", va="center",
            color="white", fontsize=12, fontweight="bold", zorder=4)

ax.set_aspect("equal")
ax.axis("off")
ax.set_title("Weighted graph")
plt.tight_layout()
plt.show()
