import matplotlib.pyplot as plt
import networkx as nx
from graph_functions import force_layout, load_graph

def draw_with_networkx(g, pos, out=None):
    # Convert custom Graph into a networkx graph
    G = nx.DiGraph() if g.directed else nx.Graph()
    for node_id, attrs in g.nodes.items():
        G.add_node(node_id, **attrs)
    for (u, v), w in g.edges.items():
        G.add_edge(u, v, weight=w)

    # 1. Calculate node sizes based on in-degree
    min_size = 100
    size_factor = 50
    in_degrees = dict(G.in_degree())
    node_sizes = [min_size + (in_degrees[node] * size_factor) for node in G.nodes()]

    # Community detection using NetworkX Louvain algorithm (falls back to greedy modularity)
    try:
        communities = list(nx.community.louvain_communities(G, weight="weight", seed=42))
    except AttributeError:
        print("community attr err")
        communities = list(nx.community.greedy_modularity_communities(G, weight="weight"))

    # Map each node to its community index
    node_community = {}
    for comm_id, comm_nodes in enumerate(communities):
        for node in comm_nodes:
            node_community[node] = comm_id

    # Color edges: intra-community edges get community color, inter-community edges get neutral gray
    palette = plt.colormaps['tab10'].resampled(len(communities))

    node_colors = [palette(node_community[node]) for node in G.nodes()]
    edge_colors = []

    for u, v in G.edges():
        c_u = node_community.get(u)
        c_v = node_community.get(v)
        if c_u is not None and c_u == c_v:
            edge_colors.append(palette(c_u))
        else:
            edge_colors.append("#cccccc")

    labels = {n: G.nodes[n].get("label", n) for n in G.nodes()}
    weights = [G[u][v]["weight"] for u, v in G.edges()]
    max_w = max(weights, default=1.0) or 1.0
    widths = [0.4 + 1 * w / max_w for w in weights]

    fig, ax = plt.subplots(figsize=(10, 8))

    # Draw nodes
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color=node_colors, alpha=0.9)

    # Draw edges with node_size=0 to connect directly to label positions
    arrow_opts = {"arrows": True, "arrowsize": 15} if G.is_directed() else {"arrows": False}
    nx.draw_networkx_edges(G, pos, width=widths, edge_color=edge_colors, alpha=0.5, node_size=node_sizes,
                           ax=ax, **arrow_opts)

    # Draw only labels (nx.draw_networkx_nodes call omitted)
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_weight="regular", ax=ax)

    # Add community legend
    if communities:
        handles = [
            plt.Line2D([0], [0], color=palette(k % 10), lw=2, label=f"Community {k + 1}")
            for k in range(len(communities))
        ]
        ax.legend(handles=handles, title="Communities", loc="upper right")

    ax.axis("off")
    fig.tight_layout()
    if out:
        fig.savefig(out, dpi=200)
        print(f"Saved to {out}")
    else:
        plt.show()


if __name__ == "__main__":
    nodes = "data/eurovision/votes2023-nodes.csv"
    edges = "data/eurovision/votes2023-edges.csv"

    graph = load_graph(nodes, edges, directed=True, id_col="id", label="Label", src="source", dst="target", weight="weight")
    print(f"{len(graph.nodes)} nodes, {len(graph.edges)} edges")
    draw_with_networkx(graph, force_layout(graph))