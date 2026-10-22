"""Import Star Wars Episode IV CSVs and generate an offline weighted explorer."""
import argparse
import csv
import json
from pathlib import Path
import networkx as nx

ROOT = Path(__file__).resolve().parent


def load_network(data_dir):
    graph = nx.Graph()
    names = {}
    with (data_dir / 'nodes.csv').open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            identifier, name = int(row['id']), row['name'].strip()
            if identifier in graph or name in names or not name:
                raise ValueError('Duplicate or empty character')
            names[name] = identifier
            graph.add_node(identifier, label=name)
    with (data_dir / 'edges.csv').open(encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            if row['source'] not in names or row['target'] not in names:
                raise ValueError('Unknown character in edge CSV')
            source, target = names[row['source']], names[row['target']]
            weight = int(row['weight'])
            if weight <= 0 or source == target or graph.has_edge(source, target):
                raise ValueError('Invalid weight, self-loop or duplicate undirected edge')
            graph.add_edge(source, target, weight=weight)
    if not graph:
        raise ValueError('No characters found')
    return graph


def build(data_dir, output):
    graph = load_network(data_dir)
    communities = (list(nx.community.greedy_modularity_communities(graph, weight='weight'))
                   if graph.number_of_edges() else [{node} for node in graph])
    communities.sort(key=lambda group: (-len(group), min(group)))
    membership = {node: index for index, group in enumerate(communities) for node in group}
    # Lay out connected components separately so an isolate cannot compress
    # the entire main network into a tiny cluster during global rescaling.
    positions = {}
    components = sorted(nx.connected_components(graph), key=lambda part: (-len(part), min(part)))
    for index, component in enumerate(components):
        local = nx.spring_layout(graph.subgraph(component), seed=42, iterations=700,
                                 weight='weight', scale=500 if index == 0 else 140)
        positions.update({node: (float(point[0]) + index * 800, float(point[1]))
                          for node, point in local.items()})
    betweenness = nx.betweenness_centrality(graph, weight=None)
    connected = nx.is_connected(graph)
    data = {
        'nodes': [dict(id=node, **attrs, degree=graph.degree(node),
                       strength=graph.degree(node, weight='weight'), community=membership[node],
                       betweenness=betweenness[node], x=float(positions[node][0]), y=float(positions[node][1]))
                  for node, attrs in graph.nodes(data=True)],
        'edges': [dict(source=a, target=b, weight=attrs['weight']) for a, b, attrs in graph.edges(data=True)],
        'meta': dict(nodes=len(graph), edges=graph.number_of_edges(), communities=len(communities),
                     components=nx.number_connected_components(graph), density=nx.density(graph),
                     clustering=nx.average_clustering(graph),
                     averagePath=nx.average_shortest_path_length(graph) if connected else None,
                     diameter=nx.diameter(graph) if connected else None),
    }
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    template = (ROOT / 'starwars_explorer.html').read_text(encoding='utf-8')
    if template.count('__GRAPH_DATA__') != 1:
        raise ValueError('Expected one data placeholder')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('__GRAPH_DATA__', payload), encoding='utf-8')
    print(f'{len(graph)} characters, {graph.number_of_edges()} weighted edges')
    print(output.resolve())
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data' / 'starwars')
    parser.add_argument('--output', type=Path, default=ROOT / 'output' / 'starwars.html')
    args = parser.parse_args()
    build(args.data_dir, args.output)
