"""Validate the published network and the directed distance-weight contract."""
from pathlib import Path
import tempfile
import unittest
import networkx as nx
from airports import ROOT, load_network


class AirportTests(unittest.TestCase):
    def test_published_csv(self):
        graph, rejected = load_network(ROOT / 'data' / 'airports')
        self.assertEqual((len(graph), graph.number_of_edges(), len(rejected)), (3503, 46389, 10))
        self.assertEqual(graph['ATL']['AUS']['distance'], 811)
        self.assertEqual(graph.nodes['FCO']['country'], 'IT')
        self.assertTrue(graph.is_directed())

    def fixture(self, folder, routes):
        folder = Path(folder)
        (folder / 'airport-node-list.csv').write_text(
            'iata,lat,lon,descr,city,country,continent\n'
            'AAA,0,0,Airport A,City A,US,NA\n'
            'BBB,1,1,Airport B,City B,US,NA\n'
            'CCC,2,2,Airport C,City C,US,NA\n', encoding='utf-8')
        (folder / 'iroutes-edges.csv').write_text('src,dest,dist\n' + routes, encoding='utf-8')
        return folder

    def test_direction_weights_and_missing_endpoints(self):
        with tempfile.TemporaryDirectory() as folder:
            graph, rejected = load_network(self.fixture(folder,
                'AAA,BBB,10\nAAA,CCC,1\nCCC,BBB,1\n1,2,10\n'))
            self.assertEqual(nx.shortest_path(graph, 'AAA', 'BBB', weight='distance'), ['AAA', 'CCC', 'BBB'])
            self.assertEqual(nx.shortest_path(graph, 'AAA', 'BBB'), ['AAA', 'BBB'])
            self.assertFalse(nx.has_path(graph, 'BBB', 'AAA'))
            self.assertEqual(len(rejected), 1)
            self.assertNotIn('1', graph)

    def test_invalid_distances_and_duplicate_routes(self):
        for rows in ['AAA,BBB,-1\n', 'AAA,BBB,nan\n', 'AAA,AAA,1\n',
                     'AAA,BBB,10\nAAA,BBB,20\n']:
            with self.subTest(rows=rows), tempfile.TemporaryDirectory() as folder:
                with self.assertRaises(ValueError):
                    load_network(self.fixture(folder, rows))


if __name__ == '__main__':
    unittest.main()
