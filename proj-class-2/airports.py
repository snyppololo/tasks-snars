"""Import the airport CSV network and generate an offline Canvas explorer."""
import argparse
import csv
import json
import math
from pathlib import Path
import networkx as nx

ROOT = Path(__file__).resolve().parent


def load_network(data_dir):
    graph = nx.DiGraph()
    with (data_dir / 'airport-node-list.csv').open(encoding='utf-8', newline='') as handle:
        for row in csv.DictReader(handle):
            code = row['iata'].strip()
            lat, lon = float(row['lat']), float(row['lon'])
            if not code or code in graph or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError(f'Invalid or duplicate airport: {code}')
            graph.add_node(code, name=row['descr'], city=row['city'], country=row['country'],
                           continent=row['continent'], lat=lat, lon=lon)
    rejected = []
    with (data_dir / 'iroutes-edges.csv').open(encoding='utf-8', newline='') as handle:
        for line, row in enumerate(csv.DictReader(handle), 2):
            source, target = row['src'].strip(), row['dest'].strip()
            distance = float(row['dist'])
            if not math.isfinite(distance) or distance <= 0:
                raise ValueError(f'Invalid distance on line {line}')
            if source not in graph or target not in graph:
                rejected.append(dict(line=line, **row, reason='Endpoint absent from airport CSV'))
                continue
            if source == target or graph.has_edge(source, target):
                raise ValueError(f'Self-loop or duplicate directed route on line {line}')
            graph.add_edge(source, target, distance=distance)
    if not graph:
        raise ValueError('No airports found')
    return graph, rejected


def build(data_dir, output):
    graph, rejected = load_network(data_dir)
    data = {
        'nodes': [dict(id=code, **attrs, incoming=graph.in_degree(code), outgoing=graph.out_degree(code),
                       strength=graph.out_degree(code, weight='distance')) for code, attrs in graph.nodes(data=True)],
        'edges': [dict(source=a, target=b, distance=attrs['distance']) for a, b, attrs in graph.edges(data=True)],
        'meta': dict(nodes=len(graph), edges=graph.number_of_edges(), rejected=len(rejected),
                     weak=nx.number_weakly_connected_components(graph),
                     strong=nx.number_strongly_connected_components(graph), density=nx.density(graph)),
    }
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace('<', '\\u003c')
    template = (ROOT / 'airports_explorer.html').read_text(encoding='utf-8')
    if template.count('__GRAPH_DATA__') != 1:
        raise ValueError('Expected exactly one data placeholder')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace('__GRAPH_DATA__', payload), encoding='utf-8')
    output.with_name('airports_import_report.json').write_text(json.dumps({
        'accepted_airports': len(graph), 'accepted_routes': graph.number_of_edges(),
        'excluded_rows': rejected}, indent=2), encoding='utf-8')
    print(f'{len(graph)} airports, {graph.number_of_edges()} routes, {len(rejected)} rejected rows')
    print(output.resolve())
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data' / 'airports')
    parser.add_argument('--output', type=Path, default=ROOT / 'output' / 'airports.html')
    args = parser.parse_args()
    build(args.data_dir, args.output)
