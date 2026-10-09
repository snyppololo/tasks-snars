"""Draw a chain: each node is connected to the next one."""

import numpy as np
import matplotlib.pyplot as plt

n = 8  # number of nodes

# Nodes on a horizontal line; edges connect consecutive nodes
vertices = list(range(n))
edges = [(i, i + 1) for i in range(n - 1)]
pos = np.column_stack((np.arange(n), np.zeros(n)))

fig, ax = plt.subplots(figsize=(10, 3))

# Edges
for i, j in edges:
    ax.plot(*zip(pos[i], pos[j]), color="gray", linewidth=1, zorder=1)

# Nodes
ax.scatter(pos[:, 0], pos[:, 1], s=500, color="tab:blue",
           edgecolor="black", zorder=2)

# Nodes labels
for k, (x, y) in enumerate(pos):
    ax.text(x, y, str(k + 1), ha="center", va="center",
            color="white", fontsize=12, fontweight="bold", zorder=3)

ax.set_aspect("equal")
ax.set_xlim(-1, n)
ax.set_ylim(-1, 1)
ax.axis("off")
ax.set_title(f"Chain with {n} nodes")
plt.tight_layout()
plt.show()
