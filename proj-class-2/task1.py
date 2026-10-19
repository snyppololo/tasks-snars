"""Week 2, task 2.1: import the 9/11 CSV network and build an offline HTML explorer."""

import argparse
import csv
import json
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://networks.skewed.de/net/terrorists_911"


def read_rows(path, required):
    """Read the catalogue's CSV format (its header begins with '# ')."""
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: missing CSV header")
        reader.fieldnames = [field.lstrip("#").strip() for field in reader.fieldnames]
        missing = required - set(reader.fieldnames)
        if missing:
            raise ValueError(f"{path}: missing columns: {', '.join(sorted(missing))}")
        for line, row in enumerate(reader, start=2):
            if None in row or any(row.get(key) is None for key in required):
                raise ValueError(f"{path}:{line}: malformed CSV row")
            yield line, row


def node_index(value, path, line):
    try:
        result = int(value)
    except (ValueError, TypeError) as error:
        raise ValueError(f"{path}:{line}: invalid node index {value!r}") from error
    if result < 0:
        raise ValueError(f"{path}:{line}: negative node index")
    return result


def load_network(nodes_path, edges_path):
    """Endpoints refer to `index`, NOT to the historical `id` column."""
    graph = nx.Graph()
    for line, row in read_rows(nodes_path, {"index", "id", "name", "group"}):
        index = node_index(row["index"], nodes_path, line)
        if index in graph:
            raise ValueError(f"{nodes_path}:{line}: duplicate node index {index}")
        # The original CSV contains a control character before Tarek Maaroufi.
        # Keep the source file intact and clean only the display label.
        label = "".join(char for char in row["name"] if char.isprintable())
        label = " ".join(label.replace("_", " ").split())
        if not label:
            raise ValueError(f"{nodes_path}:{line}: empty name")
        graph.add_node(index, label=label, original_id=row["id"].strip(),
                       group=row["group"].strip())
    if not graph:
        raise ValueError(f"{nodes_path}: no nodes")

    for line, row in read_rows(edges_path, {"source", "target"}):
        source = node_index(row["source"], edges_path, line)
        target = node_index(row["target"], edges_path, line)
        if source not in graph or target not in graph:
            raise ValueError(f"{edges_path}:{line}: edge refers to an unknown node")
        if source == target:
            raise ValueError(f"{edges_path}:{line}: self-loop is not supported")
        if graph.has_edge(source, target):
            raise ValueError(f"{edges_path}:{line}: duplicate undirected edge")
        graph.add_edge(source, target)
    return graph


def analyse(graph, seed=42):
    """Compute all measures on the complete, unweighted, undirected graph."""
    communities = (list(nx.community.greedy_modularity_communities(graph, weight=None))
                   if graph.number_of_edges() else [{node} for node in graph])
    communities.sort(key=lambda group: (-len(group), min(group)))
    membership = {node: number for number, group in enumerate(communities) for node in group}
    positions = nx.spring_layout(graph, seed=seed, iterations=700, weight=None,
                                 k=0.42, scale=600)
    betweenness = nx.betweenness_centrality(graph, normalized=True, weight=None)
    connected = nx.is_connected(graph)
    return {
        "meta": {
            "title": "9/11 · Association network",
            "source": SOURCE_URL,
            "nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
            "components": nx.number_connected_components(graph),
            "communities": len(communities), "density": nx.density(graph),
            "clustering": nx.average_clustering(graph),
            "averagePath": nx.average_shortest_path_length(graph) if connected else None,
            "diameter": nx.diameter(graph) if connected else None,
            "seed": seed,
        },
        "nodes": [
            {"id": node, **attrs, "degree": graph.degree(node),
             "betweenness": betweenness[node], "community": membership[node],
             "x": round(float(positions[node][0]), 3),
             "y": round(float(positions[node][1]), 3)}
            for node, attrs in graph.nodes(data=True)
        ],
        "edges": [{"source": source, "target": target} for source, target in graph.edges()],
    }


def build(data_dir, destination, seed=42):
    data_dir, destination = Path(data_dir), Path(destination)
    graph = load_network(data_dir / "nodes.csv", data_dir / "edges.csv")
    data = analyse(graph, seed)
    # Prevent names from terminating the embedded script element.
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    template = (ROOT / "explorer.html").read_text(encoding="utf-8")
    if template.count("__GRAPH_DATA__") != 1:
        raise ValueError("The HTML template must contain one __GRAPH_DATA__ placeholder")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(template.replace("__GRAPH_DATA__", payload), encoding="utf-8")
    print(f"{graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges; "
          f"{data['meta']['communities']} communities")
    print(destination.resolve())
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data",
                        help="Directory containing nodes.csv and edges.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "output" / "network_911.html")
    parser.add_argument("--seed", type=int, default=42, help="Reproducible layout seed")
    args = parser.parse_args()
    try:
        build(args.data_dir, args.output, args.seed)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")
