"""P3.2: compare five NetworkX layouts on the same GoT season 1 network."""
import csv
import json
from pathlib import Path
import numpy as np
import networkx as nx

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parents[1] / 'proj-class-2' / 'data'
SEED = 42
ITERATIONS = 500


def main():
    graph = nx.Graph()
    with (DATA/'got-s1-nodes.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if row['Id'] in graph:
                raise ValueError('Duplicate node')
            graph.add_node(row['Id'],label=row['Label'])
    with (DATA/'got-s1-edges.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            u,v,w=row['Source'],row['Target'],float(row['Weight'])
            if u not in graph or v not in graph or u == v or graph.has_edge(u,v) or not np.isfinite(w) or w <= 0:
                raise ValueError('Invalid edge')
            graph.add_edge(u,v,weight=w)
    communities=sorted(nx.community.greedy_modularity_communities(graph,weight='weight'),key=lambda c:(-len(c),min(c)))
    membership={node:i for i,group in enumerate(communities) for node in group}
    # All layouts compare the UNWEIGHTED topology. Interaction strength is not a path distance.
    methods=[('Random','random_layout',lambda:nx.random_layout(graph,seed=SEED),
              'Uniform random coordinates. A baseline with no attempt to reveal structure or reduce crossings.'),
             ('Circular','circular_layout',lambda:nx.circular_layout(graph),
              'Nodes lie on a circle in CSV order. All nodes are distinct, but many edges cross the centre.'),
             ('Spring','spring_layout',lambda:nx.spring_layout(graph,seed=SEED,iterations=ITERATIONS,weight=None),
              'Repulsion between nodes and attraction along edges. Often separates groups, but the result depends on initialization.'),
             ('Kamada–Kawai','kamada_kawai_layout',lambda:nx.kamada_kawai_layout(graph,weight=None),
              'Optimizes a cost based on unweighted shortest path lengths. Tries to reflect graph distances in the drawing.'),
             ('Spectral','spectral_layout',lambda:nx.spectral_layout(graph,weight=None),
              'Uses eigenvectors of the graph Laplacian. Can reveal broad divisions, but may place many nodes close together.')]
    layouts=[]
    for name,function,calculate,description in methods:
        print('Computing',function)
        raw=calculate()
        array=np.array([raw[node] for node in graph],dtype=float)
        if not np.isfinite(array).all(): raise ValueError('Invalid coordinates')
        array=nx.rescale_layout(array,scale=400)
        layouts.append(dict(name=name,function=function,description=description,
                            positions={node:[float(x),float(y)] for node,(x,y) in zip(graph,array)},
                            documentation=f'https://networkx.org/documentation/stable/reference/generated/networkx.drawing.layout.{function}.html'))
    data=dict(nodes=[dict(id=n,label=d['label'],degree=graph.degree(n),community=membership[n]) for n,d in graph.nodes(data=True)],
              edges=[dict(source=u,target=v,weight=d['weight']) for u,v,d in graph.edges(data=True)],
              layouts=layouts,seed=SEED,communities=len(communities),components=nx.number_connected_components(graph))
    template=(ROOT/'explorer.html').read_text(encoding='utf-8-sig')
    assert template.count('__GRAPH_DATA__')==1
    output=ROOT/'output';output.mkdir(exist_ok=True)
    (output/'got_layouts.html').write_text(template.replace('__GRAPH_DATA__',json.dumps(data,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')),encoding='utf-8')
    print(len(graph),'nodes;',graph.number_of_edges(),'edges;',len(layouts),'layouts')
    print(output/'got_layouts.html')


if __name__ == '__main__':
    main()
