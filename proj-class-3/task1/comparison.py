"""Run this script to generate the offline BA/ER comparison. Edit parameters below."""
from collections import Counter
from pathlib import Path
import json
import math
import networkx as nx
import ba
import er

# PARAMETERS: edit here, then run this script again.
N = 500
M = 3
SEED = 42
MATCH_EXPECTED_EDGES = True
P = 0.012  # Used only when MATCH_EXPECTED_EDGES is False.
LAYOUT_ITERATIONS = 150
ROOT = Path(__file__).resolve().parent


def analyse(graph, title, parameters):
    # Arrange components separately to keep isolated nodes visible.
    components = sorted(nx.connected_components(graph), key=lambda c: (-len(c), min(c)))
    positions = {}
    columns = max(1, math.ceil(math.sqrt(max(1, len(components)-1))))
    for i, component in enumerate(components):
        local = nx.spring_layout(graph.subgraph(component), seed=SEED,
                                 iterations=LAYOUT_ITERATIONS, scale=380 if i == 0 else 35)
        ox, oy = (0, 0) if i == 0 else (480 + ((i-1) % columns)*95, -380 + ((i-1)//columns)*95)
        positions.update({node: (float(x)+ox, float(y)+oy) for node,(x,y) in local.items()})
    degrees = dict(graph.degree())
    counts = Counter(degrees.values())
    return dict(title=title, parameters=parameters,
                nodes=[dict(id=node,degree=degrees[node],x=positions[node][0],y=positions[node][1]) for node in graph],
                edges=[dict(source=u,target=v) for u,v in graph.edges()],
                histogram=[dict(degree=k,count=counts[k]) for k in sorted(counts)],
                metrics=dict(nodes=len(graph),edges=graph.number_of_edges(),
                             meanDegree=sum(degrees.values())/len(graph),maxDegree=max(degrees.values()),
                             density=nx.density(graph),components=len(components),isolates=nx.number_of_isolates(graph)),
                top=sorted(degrees,key=lambda node:(-degrees[node],node))[:5])


def main():
    first = ba.generate(N, M, SEED)
    p = 2*first.number_of_edges()/(N*(N-1)) if MATCH_EXPECTED_EDGES else P
    second = er.generate(N, p, SEED)
    assert len(first) == len(second) == N
    for graph in (first,second):
        assert sum(dict(graph.degree()).values()) == 2*graph.number_of_edges()
        assert nx.number_of_selfloops(graph) == 0
    data=dict(seed=SEED,matched=MATCH_EXPECTED_EDGES,p=p,
              graphs=[analyse(first,'Barabási–Albert',dict(n=N,m=M,seed=SEED)),
                      analyse(second,'Erdős–Rényi',dict(n=N,p=p,seed=SEED))])
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    template=(ROOT/'explorer.html').read_text(encoding='utf-8-sig')
    if template.count('__GRAPH_DATA__') != 1:
        raise ValueError('Expected one data placeholder.')
    output=ROOT/'output';output.mkdir(exist_ok=True)
    (output/'comparison.html').write_text(template.replace('__GRAPH_DATA__',payload),encoding='utf-8')
    print('Generated:',output/'comparison.html')
    for graph in data['graphs']:
        print('BA' if graph is data['graphs'][0] else 'ER', graph['metrics'])
    print('ER probability:',p,'; matched expected edges:',MATCH_EXPECTED_EDGES)


if __name__ == '__main__':
    main()
