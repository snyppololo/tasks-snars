"""Import the Reddit hyperlink CSVs and generate an offline, filterable explorer.

Nodes CSV : node_id
Edges CSV : source, target, sentiment (+1 / -1), timestamp (ignored)

The browser page lets you raise the minimum degree with a slider, so the script
embeds every subreddit whose degree is at least --min-degree (the slider floor)
and the page filters upwards from there.  Communities, HITS scores and the layout
are computed once, here, on that embedded graph.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parent


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def read_rows(path, required):
    """Yield (line number, row) from a CSV with headers, checking required columns."""
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in required if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f'{path}: missing column(s) {missing}; found {reader.fieldnames}')
        for line, row in enumerate(reader, start=2):
            yield line, row


def load_full_graph(nodes_path, edges_path):
    """Load the directed graph, merging repeated links between the same pair.

    Every edge of the returned DiGraph carries:
      count     - number of hyperlinks from source to target
      sentiment - mean of their +1/-1 sentiment
    Every node carries the mean sentiment of the links it sends / receives.
    """
    labels = []
    for _, row in read_rows(nodes_path, ['node_id']):
        name = row['node_id'].strip()
        if name:
            labels.append(name)

    pairs = {}                      # (source, target) -> [count, sentiment sum]
    sent = {}                       # node -> [out count, out sum, in count, in sum]
    self_loops = 0
    for line, row in read_rows(edges_path, ['source', 'target']):
        source, target = row['source'].strip(), row['target'].strip()
        if not source or not target:
            continue
        if source == target:
            self_loops += 1
            continue
        raw = (row.get('sentiment') or '').strip()
        try:
            sentiment = float(raw) if raw else 1.0
        except ValueError:
            raise ValueError(f'{edges_path} line {line}: invalid sentiment {raw!r}') from None
        if not math.isfinite(sentiment):
            raise ValueError(f'{edges_path} line {line}: non-finite sentiment')
        entry = pairs.setdefault((source, target), [0, 0.0])
        entry[0] += 1
        entry[1] += sentiment
        out = sent.setdefault(source, [0, 0.0, 0, 0.0])
        out[0] += 1
        out[1] += sentiment
        inc = sent.setdefault(target, [0, 0.0, 0, 0.0])
        inc[2] += 1
        inc[3] += sentiment

    graph = nx.DiGraph()
    graph.add_nodes_from(labels)    # nodes without any link are kept here, dropped later
    for (source, target), (count, total) in pairs.items():
        graph.add_edge(source, target, count=count, sentiment=total / count)
    for node, (out_n, out_sum, in_n, in_sum) in sent.items():
        graph.nodes[node]['sent_out'] = out_sum / out_n if out_n else None
        graph.nodes[node]['sent_in'] = in_sum / in_n if in_n else None
    if not graph:
        raise ValueError('No subreddits found')
    graph.graph['self_loops'] = self_loops
    graph.graph['raw_links'] = sum(count for count, _ in pairs.values())
    return graph


def select_core(graph, floor, max_nodes):
    """Keep nodes with degree >= floor, raising the floor if that is too many nodes.

    Degree is measured on the FULL graph (distinct neighbours, in + out), which is
    what the page's slider filters on.
    """
    degrees = dict(graph.degree())
    floor = max(1, floor)
    ordered = sorted(degrees.values(), reverse=True)
    if sum(1 for value in ordered if value >= floor) > max_nodes:
        raised = ordered[max_nodes - 1]
        while sum(1 for value in ordered if value >= raised) > max_nodes:
            raised += 1
        print(f'Note: degree >= {floor} keeps too many nodes for a browser '
              f'(limit {max_nodes}); slider floor raised to {raised}.')
        floor = raised
    return [node for node, value in degrees.items() if value >= floor], floor


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def communities_of(undirected, seed):
    try:
        groups = nx.community.louvain_communities(undirected, weight='weight', seed=seed)
    except AttributeError:          # very old networkx
        groups = nx.community.greedy_modularity_communities(undirected, weight='weight')
    return sorted((set(group) for group in groups), key=lambda group: (-len(group), min(group)))


def hits_of(graph):
    """HITS on the unweighted directed graph (repeated links count once)."""
    plain = nx.DiGraph()
    plain.add_nodes_from(graph)
    plain.add_edges_from(graph.edges())
    try:
        return nx.hits(plain, max_iter=1000, tol=1e-9)
    except nx.PowerIterationFailedConvergence:
        print('Warning: HITS did not converge; hub/authority scores set to 0.')
        zeros = {node: 0.0 for node in graph}
        return zeros, dict(zeros)


def layout_of(undirected, seed, iterations):
    """Spring layout per connected component.

    The largest component gets the big spring layout; the small ones are packed
    in a grid to its right, so they cannot squash the main network.
    """
    components = sorted(nx.connected_components(undirected), key=lambda part: (-len(part), min(part)))
    main = undirected.subgraph(components[0])
    main_scale = 500 * max(1.0, len(main) / 100) ** 0.25
    print(f'Layout: main component {len(main)} nodes, {len(components) - 1} small component(s)...')
    positions = {node: (float(x), float(y)) for node, (x, y) in
                 nx.spring_layout(main, seed=seed, iterations=iterations,
                                  weight='layout_weight', scale=main_scale).items()} \
        if len(main) > 1 else {next(iter(main)): (0.0, 0.0)}
    rest = components[1:]
    if rest:
        cell = 90
        rows = max(1, math.ceil(2 * main_scale / cell))
        for index, part in enumerate(rest):
            column, row = divmod(index, rows)
            origin = (main_scale + 150 + column * cell, -main_scale + row * cell)
            if len(part) == 1:
                positions[next(iter(part))] = origin
                continue
            local = nx.spring_layout(undirected.subgraph(part), seed=seed, iterations=iterations,
                                     weight='layout_weight', scale=min(cell * 0.45, 12 * math.sqrt(len(part))))
            positions.update({node: (origin[0] + float(x), origin[1] + float(y)) for node, (x, y) in local.items()})
    return positions


def analyse(full, floor, initial_degree, max_nodes=8000, seed=42, layout_iterations=100, keep_isolates=False):
    core_nodes, floor = select_core(full, floor, max_nodes)
    graph = full.subgraph(core_nodes).copy()
    isolated = [node for node in graph if graph.degree(node) == 0]
    if isolated and not keep_isolates:
        graph.remove_nodes_from(isolated)
        print(f'Dropped {len(isolated)} node(s) whose neighbours are all below the floor '
              f'(use --keep-isolates to keep them).')
    if not graph:
        raise ValueError('No nodes left after filtering; lower --min-degree')

    # Undirected projection: weight = hyperlinks in both directions together.
    undirected = nx.Graph()
    undirected.add_nodes_from(graph)
    for source, target, attrs in graph.edges(data=True):
        count = attrs['count']
        if undirected.has_edge(source, target):
            undirected[source][target]['weight'] += count
        else:
            undirected.add_edge(source, target, weight=count)
    for _, _, attrs in undirected.edges(data=True):
        attrs['layout_weight'] = 1 + math.log(attrs['weight'])

    print('Detecting communities...')
    communities = communities_of(undirected, seed)
    membership = {node: number for number, group in enumerate(communities) for node in group}
    print('Computing HITS...')
    hubs, authorities = hits_of(graph)
    positions = layout_of(undirected, seed, layout_iterations)

    order = sorted(graph, key=lambda node: (-full.degree(node), node))
    index = {node: number for number, node in enumerate(order)}
    significant = lambda value: float(f'{value:.6g}')
    rounded = lambda value, digits: None if value is None else round(value, digits)
    degrees = [full.degree(node) for node in order]
    max_count = max((attrs['count'] for _, _, attrs in graph.edges(data=True)), default=1)

    data = {
        'meta': dict(
            title='Reddit Hyperlink Network',
            nodes=graph.number_of_nodes(), edges=graph.number_of_edges(),
            communities=len(communities), density=nx.density(graph),
            components=nx.number_connected_components(undirected),
            minDegree=floor, maxDegree=max(degrees),
            # start filtered at --initial-degree, unless the data has nothing that dense
            initialDegree=initial_degree if floor <= initial_degree <= max(degrees) else floor,
            maxCount=max_count, datasetNodes=full.number_of_nodes(),
            datasetEdges=full.number_of_edges(), datasetLinks=full.graph['raw_links'],
            isolatedDropped=0 if keep_isolates else len(isolated),
        ),
        'nodes': [dict(
            id=index[node], label=node, degree=full.degree(node),
            in_degree=full.in_degree(node), out_degree=full.out_degree(node),
            hub_score=significant(hubs[node]), authority_score=significant(authorities[node]),
            community=membership[node],
            sent_out=rounded(full.nodes[node].get('sent_out'), 3),
            sent_in=rounded(full.nodes[node].get('sent_in'), 3),
            x=round(positions[node][0], 2), y=round(positions[node][1], 2),
        ) for node in order],
        # Compact rows: [source index, target index, mean sentiment, number of links]
        'edges': [[index[source], index[target], round(attrs['sentiment'], 3), attrs['count']]
                  for source, target, attrs in graph.edges(data=True)],
    }
    return data



def build(data_dir, output, min_degree=20, initial_degree=50, max_nodes=8000, seed=42,
          layout_iterations=100, keep_isolates=False, nodes_file='reddit_nodes.csv', edges_file='reddit_edges.csv'):
    data_dir, output = Path(data_dir), Path(output)
    print('Reading CSV files...')
    full = load_full_graph(data_dir / nodes_file, data_dir / edges_file)
    print(f'Dataset: {full.number_of_nodes()} subreddits, {full.number_of_edges()} distinct '
          f'directed pairs ({full.graph["raw_links"]} hyperlinks, {full.graph["self_loops"]} self-loops ignored)')
    data = analyse(full, min_degree, initial_degree, max_nodes, seed, layout_iterations, keep_isolates)

    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', '\\u003c')
    template = (ROOT / 'reddit_explorer.html').read_text(encoding='utf-8')
    if template.count('__GRAPH_DATA__') != 1:
        raise ValueError('Expected exactly one data placeholder in reddit_explorer.html')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('__GRAPH_DATA__', payload), encoding='utf-8')
    meta = data['meta']
    print(f'{meta["nodes"]} subreddits (degree >= {meta["minDegree"]}), {meta["edges"]} links, '
          f'{meta["communities"]} communities')
    print(f'{output.resolve()}  ({output.stat().st_size / 1e6:.1f} MB)')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data')
    parser.add_argument('--nodes-file', default='reddit_nodes.csv')
    parser.add_argument('--edges-file', default='reddit_edges.csv')
    parser.add_argument('--output', type=Path, default=ROOT / 'output' / 'reddit_explorer_out.html')
    parser.add_argument('--min-degree', type=int, default=20,
                        help='slider floor: only subreddits with at least this degree are embedded')
    parser.add_argument('--initial-degree', type=int, default=50,
                        help='min degree the page starts with (the slider can go from the floor upwards)')
    parser.add_argument('--max-nodes', type=int, default=8000,
                        help='safety limit; the floor is raised automatically if more nodes qualify')
    parser.add_argument('--layout-iterations', type=int, default=100)
    parser.add_argument('--keep-isolates', action='store_true',
                        help='keep nodes that have no link to another embedded node')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()
    build(args.data_dir, args.output, args.min_degree, args.initial_degree, args.max_nodes, args.seed,
          args.layout_iterations, args.keep_isolates, args.nodes_file, args.edges_file)
