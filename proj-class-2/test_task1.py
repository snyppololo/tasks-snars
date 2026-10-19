"""Data-contract checks for the CSV importer and generated document."""

import json
from pathlib import Path
import tempfile
import unittest

import networkx as nx

from task1 import ROOT, analyse, build, load_network


class ImportTests(unittest.TestCase):
    def test_published_network_and_index_mapping(self):
        graph = load_network(ROOT / "data/nodes.csv", ROOT / "data/edges.csv")
        self.assertEqual((len(graph), graph.number_of_edges()), (62, 152))
        self.assertTrue(nx.is_connected(graph))
        self.assertTrue(graph.has_edge(0, 1))
        self.assertEqual(graph.nodes[0]["label"], "Samir Kashk")
        self.assertEqual(graph.nodes[1]["label"], "Essid Sami Ben Khemais")
        self.assertEqual(graph.nodes[1]["original_id"], "5")
        self.assertEqual(graph.nodes[11]["label"], "Mohamed Atta")
        self.assertEqual(graph.degree(11), 22)
        self.assertEqual(graph.nodes[9]["label"], "Tarek Maaroufi")

    def fixture(self, folder, edges="0,1\n", nodes=None):
        nodes = nodes or "# index, id, name, group\n0,10,Person_A,0\n1,20,Person_B,1\n2,30,Person_C,1\n"
        node_path, edge_path = Path(folder) / "nodes.csv", Path(folder) / "edges.csv"
        node_path.write_text(nodes, encoding="utf-8")
        edge_path.write_text("# source, target\n" + edges, encoding="utf-8")
        return node_path, edge_path

    def test_preserves_isolates_and_disconnected_metrics(self):
        with tempfile.TemporaryDirectory() as folder:
            graph = load_network(*self.fixture(folder))
            self.assertEqual(graph.degree(2), 0)
            data = analyse(graph)
            self.assertEqual(data["meta"]["components"], 2)
            self.assertIsNone(data["meta"]["averagePath"])
            self.assertIsNone(data["meta"]["diameter"])

    def test_rejects_missing_endpoints_self_loops_and_duplicates(self):
        for edges, message in [("0,10\n", "unknown node"), ("0,0\n", "self-loop"),
                               ("0,1\n1,0\n", "duplicate undirected edge")]:
            with self.subTest(edges=edges), tempfile.TemporaryDirectory() as folder:
                with self.assertRaisesRegex(ValueError, message):
                    load_network(*self.fixture(folder, edges))

    def test_rejects_duplicate_nodes_and_wrong_schema(self):
        for nodes, message in [
            ("index,id,name,group\n0,10,A,0\n0,20,B,0\n", "duplicate node index"),
            ("id,name,group\n0,A,0\n", "missing columns: index"),
            ("index,id,name,group\n0,10,A\n", "malformed CSV row"),
        ]:
            with self.subTest(nodes=nodes), tempfile.TemporaryDirectory() as folder:
                with self.assertRaisesRegex(ValueError, message):
                    load_network(*self.fixture(folder, nodes=nodes))

    def test_empty_edges_still_produce_valid_statistics(self):
        with tempfile.TemporaryDirectory() as folder:
            graph = load_network(*self.fixture(folder, edges=""))
            data = analyse(graph)
            self.assertEqual(data["meta"]["components"], 3)
            self.assertEqual(data["meta"]["density"], 0)
            self.assertTrue(all(node["betweenness"] == 0 for node in data["nodes"]))

    def test_html_escapes_names_and_embeds_complete_data(self):
        with tempfile.TemporaryDirectory() as folder:
            self.fixture(folder, nodes="index,id,name,group\n0,10,</script><script>alert(1)</script>,0\n1,20,B,1\n")
            output = Path(folder) / "output.html"
            data = build(folder, output)
            html = output.read_text(encoding="utf-8")
            self.assertNotIn("</script><script>alert(1)</script>", html)
            payload = html.split('<script id="graph-data" type="application/json">')[1].split("</script>")[0]
            self.assertEqual(json.loads(payload), data)
            self.assertNotIn("__GRAPH_DATA__", html)


if __name__ == "__main__":
    unittest.main()
