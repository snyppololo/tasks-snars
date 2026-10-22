import math

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from graph_functions import load_graph, force_layout

# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------
def draw_graph(g, pos):
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_axes([0, 0, 1, 1])  # axes fill the whole window, no margins
    ax.set_xlim(0, 1)  # layout coordinates already lie in [0.05, 0.95]
    ax.set_ylim(0, 1)
    ax.axis("off")  # no aspect="equal": the graph stretches to the window
    size = 900

    # edges (drawn first so nodes sit on top)
    max_w = max(g.edges.values(), default=1.0) or 1.0
    for (u, v), w in g.edges.items():
        if u == v:
            continue  # self-loops are not drawn
        lw = 1 + 9 * w / max_w
        r_u = math.sqrt(size / math.pi)  # node radius in points
        r_v = math.sqrt(size / math.pi)
        arrow = FancyArrowPatch(
            pos[u], pos[v],
            arrowstyle="-|>,head_length=8,head_width=4" if g.directed else "-",
            mutation_scale=1, linewidth=lw, color="gray", zorder=1, shrinkA=r_u, shrinkB=r_v
        )
        ax.add_patch(arrow)
        mx = (pos[u][0] + pos[v][0]) / 2
        my = (pos[u][1] + pos[v][1]) / 2

        # Draw weights as numbers on the edges
        # ax.text(mx, my, f"{w:g}", fontsize=8, ha="center", va="center", zorder=3,
        #         bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    # nodes
    ids = list(g.nodes)

    # Plot of edges using IDs
    ax.scatter([pos[i][0] for i in ids], [pos[i][1] for i in ids],
               edgecolors="black", linewidths=0.8, zorder=2, s=size)

    # Plot of nodes using Labels
    for i in ids:
        ax.text(pos[i][0], pos[i][1], g.nodes[i].get("Label", i),
                ha="center", va="center", fontsize=9, zorder=4, clip_on=True)

    # fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    nodes = "data/got-s1-nodes.csv"
    edges = "data/got-s1-edges.csv"

    graph = load_graph(nodes, edges, directed=False, id_col="Id", label="Label", src="Source", dst="Target", weight="Weight")
    print(f"{len(graph.nodes)} nodes, {len(graph.edges)} edges")
    draw_graph(graph, force_layout(graph))
