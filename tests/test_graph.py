import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from explorer.graph import Graph


class TestGraph(unittest.TestCase):
    def test_add_remove_and_reactivate_vertex(self):
        g = Graph()
        self.assertTrue(g.add_vertex(0))
        self.assertTrue(g.add_vertex(3))
        # Menambah vertex yang sudah hidup harus gagal
        self.assertFalse(g.add_vertex(3))
        # Vertex celah (1, 2) belum aktif sehingga masih bisa ditambahkan
        self.assertTrue(g.add_vertex(1))

        self.assertTrue(g.add_edge(0, 3, "contain"))
        self.assertTrue(g.add_edge(3, 1, "link"))
        self.assertTrue(g.has_link_target(3))

        # Hapus vertex 3
        self.assertTrue(g.remove_vertex(3))
        self.assertFalse(g.remove_vertex(3))
        self.assertFalse(g.alive[3])
        self.assertEqual(g.out_edges(0), [])
        self.assertEqual(g.out_edges(3), [])
        self.assertEqual(g.incoming[1], [])

        # Aktifkan ulang id 3 yang sebelumnya dihapus
        self.assertTrue(g.add_vertex(3))
        self.assertTrue(g.alive[3])
        self.assertEqual(g.out_edges(3), [])
        self.assertEqual(g.incoming[3], [])
        self.assertFalse(g.has_link_target(3))

    def test_edge_validation_and_copy_out_edges(self):
        g = Graph()
        g.add_vertex(0)
        g.add_vertex(1)

        # Edge ke vertex tidak hidup atau kind tidak valid ditolak
        self.assertFalse(g.add_edge(0, 2, "contain"))
        self.assertFalse(g.add_edge(0, 1, "invalid_kind"))

        self.assertTrue(g.add_edge(0, 1, "contain"))
        # Duplikat (target, kind) ditolak
        self.assertFalse(g.add_edge(0, 1, "contain"))
        # Edge ke target sama tetapi kind berbeda diperbolehkan
        self.assertTrue(g.add_edge(0, 1, "link"))
        self.assertTrue(g.has_link_target(0))

        edges_copy = g.out_edges(0)
        self.assertEqual(edges_copy, [(1, "contain"), (1, "link")])
        # Mutasi pada salinan tidak mengubah struktur internal graph
        edges_copy.clear()
        self.assertEqual(g.out_edges(0), [(1, "contain"), (1, "link")])

        # Hapus edge
        self.assertTrue(g.remove_edge(0, 1))
        self.assertEqual(g.out_edges(0), [])
        self.assertEqual(g.incoming[1], [])
        self.assertFalse(g.has_link_target(0))

    def test_remove_vertex_cleans_incoming_link_edges(self):
        g = Graph()
        for v in range(4):
            g.add_vertex(v)

        # 0 -> 1 (contain), 0 -> 2 (link), 3 -> 2 (link)
        g.add_edge(0, 1, "contain")
        g.add_edge(0, 2, "link")
        g.add_edge(3, 2, "link")
        self.assertTrue(g.has_link_target(0))
        self.assertTrue(g.has_link_target(3))

        # Hapus target link (vertex 2)
        self.assertTrue(g.remove_vertex(2))

        # Semua edge link yang mengarah ke 2 harus bersih dari 0 dan 3
        self.assertEqual(g.out_edges(0), [(1, "contain")])
        self.assertFalse(g.has_link_target(0))
        self.assertEqual(g.out_edges(3), [])
        self.assertFalse(g.has_link_target(3))

        # Traversal dengan follow_links=True tidak lagi mengunjungi 2
        self.assertEqual(
            g.traverse(0, follow_links=True),
            [(0, 0, "ok"), (1, 1, "ok")],
        )

    def test_cycle_detection_self_loop(self):
        g = Graph()
        g.add_vertex(0)
        g.add_edge(0, 0, "link")

        self.assertEqual(g.traverse(0, follow_links=False), [(0, 0, "ok")])
        self.assertEqual(
            g.traverse(0, follow_links=True),
            [(0, 0, "ok"), (0, 1, "cycle")],
        )

    def test_cycle_detection_ancestor_loop(self):
        g = Graph()
        for v in range(3):
            g.add_vertex(v)

        # 0 --contain--> 1 --contain--> 2 --link--> 0
        g.add_edge(0, 1, "contain")
        g.add_edge(1, 2, "contain")
        g.add_edge(2, 0, "link")

        self.assertEqual(
            g.traverse(0, follow_links=False),
            [(0, 0, "ok"), (1, 1, "ok"), (2, 2, "ok")],
        )
        self.assertEqual(
            g.traverse(0, follow_links=True),
            [(0, 0, "ok"), (1, 1, "ok"), (2, 2, "ok"), (0, 3, "cycle")],
        )

    def test_cycle_detection_mutual_links(self):
        g = Graph()
        for v in range(3):
            g.add_vertex(v)

        # 0 contains 1 and 2; 1 and 2 link to each other
        g.add_edge(0, 1, "contain")
        g.add_edge(0, 2, "contain")
        g.add_edge(1, 2, "link")
        g.add_edge(2, 1, "link")

        visited = g.traverse(0, follow_links=True, order_key=lambda x: x)
        self.assertEqual(
            visited,
            [
                (0, 0, "ok"),
                (1, 1, "ok"),
                (2, 2, "ok"),
                (1, 3, "cycle"),
                (2, 1, "ok"),
                (1, 2, "ok"),
                (2, 3, "cycle"),
            ],
        )

    def test_twin_links_to_same_target_displayed_twice_without_cycle(self):
        g = Graph()
        # 0 (root) -> 1 (folder_a), 2 (folder_b), 3 (shared_target) -> 4 (file_inside)
        for v in range(5):
            g.add_vertex(v)

        g.add_edge(0, 1, "contain")
        g.add_edge(0, 2, "contain")
        g.add_edge(3, 4, "contain")
        # Dua link kembar di cabang berbeda mengarah ke target 3 yang sama
        g.add_edge(1, 3, "link")
        g.add_edge(2, 3, "link")

        visited = g.traverse(0, follow_links=True, order_key=lambda x: x)
        self.assertEqual(
            visited,
            [
                (0, 0, "ok"),
                (1, 1, "ok"),
                (3, 2, "ok"),
                (4, 3, "ok"),
                (2, 1, "ok"),
                (3, 2, "ok"),
                (4, 3, "ok"),
            ],
        )

        # Juga uji saat satu node punya edge contain sekaligus link ke target yang sama
        g2 = Graph()
        for v in range(3):
            g2.add_vertex(v)
        g2.add_edge(0, 1, "contain")
        g2.add_edge(0, 1, "link")
        g2.add_edge(1, 2, "contain")

        self.assertEqual(
            g2.traverse(0, follow_links=True, order_key=lambda x: x),
            [
                (0, 0, "ok"),
                (1, 1, "ok"),
                (2, 2, "ok"),
                (1, 1, "ok"),
                (2, 2, "ok"),
            ],
        )

    def test_5000_vertex_chain_no_recursion_error(self):
        g = Graph()
        total = 5000
        for v in range(total):
            self.assertTrue(g.add_vertex(v))
        for v in range(total - 1):
            self.assertTrue(g.add_edge(v, v + 1, "contain"))

        visited = g.traverse(0, follow_links=True)
        self.assertEqual(len(visited), total)
        self.assertEqual(visited[0], (0, 0, "ok"))
        self.assertEqual(visited[-1], (total - 1, total - 1, "ok"))

        # Pastikan penghapusan vertex di tengah rantai panjang tetap berjalan bersih
        self.assertTrue(g.remove_vertex(2500))
        truncated = g.traverse(0)
        self.assertEqual(len(truncated), 2500)


if __name__ == "__main__":
    unittest.main()