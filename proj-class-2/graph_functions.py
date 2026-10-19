import math
import random
import pandas as pd

# --------------------------------------------------------------------------
# Graph data structure
# --------------------------------------------------------------------------
class Graph:
    def __init__(self, directed=False):
        self.directed = directed
        self.nodes = {}  # id -> dict of attributes
        self.adj = {}  # id -> {neighbor_id: weight}
        self.edges = {}  # (u, v) -> weight   (one entry per drawn edge)

    def add_node(self, node_id, **attrs):
        self.nodes.setdefault(node_id, {}).update(attrs)
        self.adj.setdefault(node_id, {})

    def add_edge(self, u, v, weight=1.0):
        for n in (u, v):
            if n not in self.nodes:
                print(f"Warning: node '{n}' not in nodes CSV; adding it.")
                self.add_node(n)
        self.adj[u][v] = weight
        if not self.directed:
            self.adj[v][u] = weight
            # store undirected edges under one canonical key
            key = (u, v) if str(u) <= str(v) else (v, u)
        else:
            key = (u, v)
        self.edges[key] = weight



# --------------------------------------------------------------------------
# CSV loading
# --------------------------------------------------------------------------
def load_graph(nodes_csv, edges_csv, directed=False,
               id_col="id", label="label", src="source", dst="target", weight="weight"):

    g = Graph(directed)

    # ids are read as strings so "1" in nodes.csv matches "1" in edges.csv
    nodes = pd.read_csv(nodes_csv, dtype={id_col: str}, encoding="utf-8-sig")
    edges = pd.read_csv(edges_csv, dtype={src: str, dst: str}, encoding="utf-8-sig")

    if id_col not in nodes.columns:
        raise ValueError(f"nodes CSV needs an '{id_col}' column. Found: {list(nodes.columns)}")
    missing = {src, dst, weight} - set(edges.columns)
    if missing:
        raise ValueError(f"edges CSV is missing columns: {missing}. Found: {list(edges.columns)}")

    # nodes first, so isolated nodes still appear; other columns become attributes
    for _, row in nodes.iterrows():
        attrs = {k: v for k, v in row.items() if k != id_col and pd.notna(v)}
        g.add_node(str(row[id_col]).strip(), **attrs)

    # edges: drop rows with missing endpoints or non-numeric weights
    edges[weight] = pd.to_numeric(edges[weight], errors="coerce")
    bad = edges[edges[[src, dst, weight]].isna().any(axis=1)]
    for idx in bad.index:
        print(f"Skipping edges row {idx + 2}: missing value or bad weight")
    edges = edges.drop(bad.index)

    for row in edges.itertuples(index=False):
        g.add_edge(str(getattr(row, src)).strip(), str(getattr(row, dst)).strip(),
                   float(getattr(row, weight)))
    return g


# --------------------------------------------------------------------------
# Layout: Fruchterman-Reingold force-directed placement
# --------------------------------------------------------------------------
def force_layout(g, iterations=500, seed=42):
    rng = random.Random(seed)
    ids = list(g.nodes)
    n = len(ids)
    if n == 0:
        return {}
    if n == 1:
        return {ids[0]: (0.5, 0.5)}
    pos = {i: [rng.random(), rng.random()] for i in ids}

    k = math.sqrt(1.0 / n)  # ideal edge length
    max_w = max(g.edges.values(), default=1.0) or 1.0
    gravity = 2.0
    t = 0.1  # "temperature": max move per step
    cooling = t / (iterations + 1)

    for _ in range(iterations):
        disp = {i: [0.0, 0.0] for i in ids}

        # repulsion between every pair of nodes
        for a in range(n):
            for b in range(a + 1, n):
                u, v = ids[a], ids[b]
                dx = pos[u][0] - pos[v][0]
                dy = pos[u][1] - pos[v][1]
                dist = math.hypot(dx, dy) or 1e-6
                force = k * k / dist
                fx, fy = dx / dist * force, dy / dist * force
                disp[u][0] += fx;
                disp[u][1] += fy
                disp[v][0] -= fx;
                disp[v][1] -= fy

        # attraction along edges (heavier edge = stronger pull)
        for (u, v), w in g.edges.items():
            if u == v:
                continue
            dx = pos[u][0] - pos[v][0]
            dy = pos[u][1] - pos[v][1]
            dist = math.hypot(dx, dy) or 1e-6
            force = (dist * dist / k) * (0.5 + w / max_w)
            fx, fy = dx / dist * force, dy / dist * force
            disp[u][0] -= fx;
            disp[u][1] -= fy
            disp[v][0] += fx;
            disp[v][1] += fy

        # weak gravity toward the centre keeps disconnected nodes close
        for i in ids:
            disp[i][0] -= (pos[i][0] - 0.5) * gravity
            disp[i][1] -= (pos[i][1] - 0.5) * gravity

        # move nodes, capped by the temperature
        for i in ids:
            dx, dy = disp[i]
            d = math.hypot(dx, dy) or 1e-6
            step = min(d, t)
            pos[i][0] += dx / d * step
            pos[i][1] += dy / d * step
        t -= cooling

    # normalise to [0.05, 0.95] so nothing touches the border
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    sx = (maxx - minx) or 1.0
    sy = (maxy - miny) or 1.0
    return {i: (0.05 + 0.9 * (p[0] - minx) / sx,
                0.05 + 0.9 * (p[1] - miny) / sy) for i, p in pos.items()}
