"""Check name-based endpoints, scene weights and isolated characters."""
from pathlib import Path
import tempfile
import unittest
from starwars import ROOT, load_network


class StarWarsTests(unittest.TestCase):
    def test_published_graph(self):
        graph = load_network(ROOT / 'data' / 'starwars')
        self.assertEqual((len(graph), graph.number_of_edges()), (22, 60))
        self.assertEqual(graph.nodes[0]['label'], 'R2-D2')
        self.assertEqual(graph[0][2]['weight'], 17)
        self.assertEqual(graph.degree(21), 0)  # GOLD FIVE remains in the nodes file.

    def test_invalid_edges(self):
        for edge in ['A,X,1\n', 'A,B,0\n', 'A,B,1.5\n', 'A,A,1\n', 'A,B,1\nB,A,2\n']:
            with self.subTest(edge=edge), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / 'nodes.csv').write_text('name,id\nA,10\nB,20\n', encoding='utf-8')
                (root / 'edges.csv').write_text('source,target,weight\n' + edge, encoding='utf-8')
                with self.assertRaises(ValueError):
                    load_network(root)


if __name__ == '__main__':
    unittest.main()
