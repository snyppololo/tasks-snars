"""Same pipeline as graph_from_csvs.py, but the DRAWING is done by networkx.

Still written by hand (imported from graph_from_csvs.py):
    - the Graph class and CSV loading
    - the force-directed layout

Delegated to libraries:
    - drawing nodes, edges, labels and arrows (networkx.draw_networkx_* on top of matplotlib)

Keep both files in the same folder.

Usage:
    python graph_from_csvs_nxdraw.py nodes.csv edges.csv
    python graph_from_csvs_nxdraw.py nodes.csv edges.csv --directed --out graph.png
"""
import matplotlib.pyplot as plt
import networkx as nx
from graph_functions import force_layout, load_graph

def draw_with_networkx(g, pos, out=None):
    # Convert our own Graph into a networkx graph, only so networkx can draw it.
    G = nx.DiGraph() if g.directed else nx.Graph()
    for node_id, attrs in g.nodes.items():
        G.add_node(node_id, **attrs)
    for (u, v), w in g.edges.items():
        G.add_edge(u, v, weight=w)

    # node styling from optional columns
    def size(n):
        try:
            return float(G.nodes[n].get("size", 900))
        except ValueError:
            return 900.0

    groups = sorted({d["group"] for _, d in G.nodes(data=True) if "group" in d})
    cmap = plt.get_cmap("tab10")
    colors = [cmap(groups.index(G.nodes[n]["group"]) % 10) if "group" in G.nodes[n]
              else "#9ecae1" for n in G.nodes()]
    sizes = [size(n) for n in G.nodes()]
    labels = {n: G.nodes[n].get("Label", n) for n in G.nodes()}

    weights = [G[u][v]["weight"] for u, v in G.edges()]
    max_w = max(weights, default=1.0) or 1.0
    widths = [1 + 9 * w / max_w for w in weights]
    edge_labels = {(u, v): f"{d['weight']:g}" for u, v, d in G.edges(data=True)}

    fig, ax = plt.subplots(figsize=(10, 8))
    nx.draw_networkx_nodes(G, pos, node_size=sizes, node_color=colors,
                           edgecolors="black", linewidths=0.8, ax=ax)
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=9, ax=ax)
    arrow_opts = {"arrows": True, "arrowsize": 15} if G.is_directed() else {"arrows": False}
    nx.draw_networkx_edges(G, pos, width=widths, edge_color="gray",
                           node_size=sizes, ax=ax, **arrow_opts)
    # nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=8, ax=ax)

    if groups:
        handles = [plt.Line2D([], [], marker="o", ls="", color=cmap(k % 10), label=grp)
                   for k, grp in enumerate(groups)]
        ax.legend(handles=handles, title="group", loc="upper right")

    ax.axis("off")
    fig.tight_layout()
    if out:
        fig.savefig(out, dpi=200)
        print(f"Saved to {out}")
    else:
        plt.show()


if __name__ == "__main__":
    nodes = "data/got-s1-nodes.csv"
    edges = "data/got-s1-edges.csv"

    graph = load_graph(nodes, edges, directed=False, id_col="Id", label="Label", src="Source", dst="Target",
                       weight="Weight")
    print(f"{len(graph.nodes)} nodes, {len(graph.edges)} edges")
    draw_with_networkx(graph, force_layout(graph))