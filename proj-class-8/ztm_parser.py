"""
Parser for ZTM Warszawa GTFS data. Unzip data into a "gtfs" folder

How to use:
import ztm_parser
data = ztm_parser.load_gtfs("gtfs", service_id="0_2")
G_all = ztm_parser.build_graph(data)
G_tram = ztm_parser.build_graph(data, route_type=0)


Nodes are stops (stop_id) with name, lat, lon
Edge between two stops if a bus/tram/train goes directly from one to the other

LLMs helped to create the parser.
"""

import pandas as pd
import networkx as nx

MODES = {0: "tram", 1: "metro", 2: "rail", 3: "bus"}


def load_gtfs(folder, service_id="0_2"):
    stops = pd.read_csv(folder + "/stops.txt")
    routes = pd.read_csv(folder + "/routes.txt")
    trips = pd.read_csv(folder + "/trips.txt")

    if service_id not in list(trips["service_id"]):
        raise ValueError("no service_id " + service_id + " in this data, check calendar.txt")

    trips = trips[trips["service_id"] == service_id]
    trips = trips.merge(routes[["route_id", "route_type"]], on="route_id")

    # stop_times.txt is very big so read it in parts and keep only the trips from the chosen day
    columns = ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]
    parts = []
    for chunk in pd.read_csv(
        folder + "/stop_times.txt",
        usecols=columns,
        chunksize=1000000,
    ):
        parts.append(chunk[chunk["trip_id"].isin(trips["trip_id"])])
    stop_times = pd.concat(parts)
    stop_times = stop_times.sort_values(["trip_id", "stop_sequence"])

    data = {"stops": stops, "routes": routes, "trips": trips, "stop_times": stop_times}
    return data


def build_graph(data, route_type=None):
    """
    route_type: 0 tram, 2 rail, 3 bus, None = everything
    """
    stops = data["stops"]
    trips = data["trips"]
    stop_times = data["stop_times"]

    if route_type is not None:
        trips = trips[trips["route_type"] == route_type]

    stop_times = stop_times[stop_times["trip_id"].isin(trips["trip_id"])]
    st_trip = list(stop_times["trip_id"])
    st_stop = list(stop_times["stop_id"])

    G = nx.Graph()
    for i in range(1, len(st_trip)):
        # connect a stop with the previous one, but only within the same trip
        if st_trip[i] != st_trip[i - 1]:
            continue
        if st_stop[i] != st_stop[i - 1]:
            G.add_edge(st_stop[i - 1], st_stop[i])

    # add name and coordinates to the stops
    stop_ids = list(stops["stop_id"])
    names = list(stops["stop_name"])
    lats = list(stops["stop_lat"])
    lons = list(stops["stop_lon"])
    for i in range(len(stop_ids)):
        if stop_ids[i] in G:
            G.nodes[stop_ids[i]]["name"] = names[i]
            G.nodes[stop_ids[i]]["lat"] = lats[i]
            G.nodes[stop_ids[i]]["lon"] = lons[i]

    return G


def build_layers(data):
    """
    one graph for every type of transport that is in the data
    """
    layers = {}
    for t in MODES:
        if t in list(data["trips"]["route_type"]):
            layers[MODES[t]] = build_graph(data, route_type=t)
    return layers
