import networkx as nx
import pandas as pd
from collections import Counter

def convert_gps_coordinates(lat, lon, min_lat, max_lat, min_lon, max_lon):
    gps_lat = (lat-min_lat) / (max_lat - min_lat)
    gps_lon = (lon-min_lon) / (max_lon - min_lon)
    return gps_lat, gps_lon

def get_gps_coordinates_graph(graph: nx.Graph, stops, scale=1):
    gps_coordinates = {}
    nodes = list(graph.nodes())  # list of node ids, have to match with stops df
    for node in nodes:
        result = stops.query("stop_id == @node")  # returns the matched row
        gps_coordinates[node] = (
            result["gps_lon"].iloc[0] * scale,
            result["gps_lat"].iloc[0] * scale,
        )
    return gps_coordinates

def parse_time_to_seconds(time_str: str) -> int:
    parts = str(time_str).strip().split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2]) if len(parts) > 2 else 0
    return hours * 3600 + minutes * 60 + seconds

def build_temporal_network(
    times: pd.DataFrame,
    window_minutes: int = 15
) -> dict[int, nx.Graph]:
    window_sec = window_minutes * 60
    num_windows = (24 * 60) // window_minutes

    df = times.copy()
    df["dep_sec"] = df["departure_time"].apply(parse_time_to_seconds)
    df = df.sort_values(["trip_id", "stop_sequence"]).reset_index(drop=True)

    # pair each stop with the next stop
    grouped = df.groupby("trip_id", sort=False)
    df["next_stop_id"] = grouped["stop_id"].shift(-1)
    df["arr_sec"] = grouped["dep_sec"].shift(-1)

    # remove terminal rows and self loops
    segments = df.dropna(subset=["next_stop_id"]).copy()
    segments = segments[segments["stop_id"] != segments["next_stop_id"]]

    segments["bin"] = (segments["dep_sec"] // window_sec) % num_windows

    # normalize for trips in both directions
    u_vals = segments["stop_id"].values
    v_vals = segments["next_stop_id"].values
    segments["u"] = [min(u, v) for u, v in zip(u_vals, v_vals)]
    segments["v"] = [max(u, v) for u, v in zip(u_vals, v_vals)]

    nodes_set = sorted(set(segments["u"]).union(set(segments["v"])))
    snapshots: dict[int, nx.Graph] = {}

    for b in range(num_windows):
        G = nx.Graph()
        G.add_nodes_from(nodes_set)
        slice_df = segments[segments["bin"] == b]

        # count how many trips use each edge in this hour
        edge_counts = Counter(zip(slice_df["u"], slice_df["v"]))
        for (u, v), weight in edge_counts.items():
            G.add_edge(u, v, weight=weight)
        snapshots[b] = G

    return snapshots