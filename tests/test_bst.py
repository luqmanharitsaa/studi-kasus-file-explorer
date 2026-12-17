import os
import random
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from explorer.bst import BST, BSTNode


class TestBST(unittest.TestCase):
    def test_empty_tree_initial_state(self):
        bst = BST()
        self.assertIsNone(bst.root)
        self.assertEqual(bst.size, 0)
        self.assertEqual(len(bst), 0)
        self.assertEqual(bst.last_visited, 0)
        self.assertEqual(bst.height(), 0)
        self.assertEqual(bst.inorder(), [])
        self.assertIsNone(bst.search("tidak_ada.txt"))
        self.assertFalse(bst.remove("tidak_ada.txt"))

    def test_insert_and_duplicate_not_overwritten(self):
        bst = BST()
        self.assertTrue(bst.insert("main.py", "file_1"))
        self.assertTrue(bst.insert("app.py", "file_2"))
        self.assertTrue(bst.insert("utils.py", "file_3"))
        self.assertEqual(len(bst), 3)

        # Insert duplikat harus mengembalikan False dan tidak menimpa value lama
        self.assertFalse(bst.insert("app.py", "file_baru"))
        self.assertEqual(len(bst), 3)
        self.assertEqual(bst.search("app.py"), "file_2")

    def test_search_existing_and_missing(self):
        bst = BST()
        items = [("docs", 1), ("bin", 2), ("src", 3), ("assets", 4), ("tests", 5)]
        for k, v in items:
            bst.insert(k, v)

        for k, v in items:
            self.assertEqual(bst.search(k), v)

        self.assertIsNone(bst.search("aaa"))
        self.assertIsNone(bst.search("zzz"))
        self.assertIsNone(bst.search("lib"))

    def test_remove_leaf_node(self):
        bst = BST()
        bst.insert("m", 1)
        bst.insert("f", 2)
        bst.insert("s", 3)

        # Hapus daun non-root
        self.assertTrue(bst.remove("f"))
        self.assertEqual(len(bst), 2)
        self.assertIsNone(bst.search("f"))
        self.assertEqual(bst.inorder(), [("m", 1), ("s", 3)])

        # Hapus sisa hingga root menjadi daun lalu hapus root
        self.assertTrue(bst.remove("s"))
        self.assertTrue(bst.remove("m"))
        self.assertEqual(len(bst), 0)
        self.assertIsNone(bst.root)
        self.assertEqual(bst.height(), 0)
        self.assertFalse(bst.remove("m"))

    def test_remove_node_with_one_child(self):
        bst = BST()
        #       m
        #      / \
        #     f   s
        #    /     \
        #   c       x
        for k, v in [("m", 1), ("f", 2), ("c", 3), ("s", 4), ("x", 5)]:
            bst.insert(k, v)

        # Hapus node dengan hanya anak kiri
        self.assertTrue(bst.remove("f"))
        self.assertIsNone(bst.search("f"))
        self.assertEqual(bst.search("c"), 3)
        self.assertEqual(len(bst), 4)

        # Hapus node dengan hanya anak kanan
        self.assertTrue(bst.remove("s"))
        self.assertIsNone(bst.search("s"))
        self.assertEqual(bst.search("x"), 5)
        self.assertEqual(len(bst), 3)
        self.assertEqual(bst.inorder(), [("c", 3), ("m", 1), ("x", 5)])

        # Hapus root yang hanya punya satu anak
        bst_single_root = BST()
        bst_single_root.insert("root", 10)
        bst_single_root.insert("left_child", 20)
        self.assertTrue(bst_single_root.remove("root"))
        self.assertEqual(len(bst_single_root), 1)
        self.assertEqual(bst_single_root.root.key, "left_child")
        self.assertEqual(bst_single_root.root.value, 20)

    def test_remove_two_children_direct_right_successor(self):
        # Successor adalah anak kanan langsung dari node yang dihapus (succ.left is None)
        #        m
        #       / \
        #      f   s
        #         / \
        #        p   x
        #             \
        #              z
        bst = BST()
        for k, v in [("m", 1), ("f", 2), ("s", 3), ("p", 4), ("x", 5), ("z", 6)]:
            bst.insert(k, v)

        # Hapus "s": dua anak ("p" dan "x"), successor adalah "x" (anak kanan langsung, punya anak kanan "z")
        self.assertTrue(bst.remove("s"))
        self.assertIsNone(bst.search("s"))
        self.assertEqual(len(bst), 5)
        self.assertEqual(
            bst.inorder(),
            [("f", 2), ("m", 1), ("p", 4), ("x", 5), ("z", 6)],
        )
        self.assertEqual(bst.root.right.key, "x")
        self.assertEqual(bst.root.right.left.key, "p")
        self.assertEqual(bst.root.right.right.key, "z")

    def test_remove_two_children_deep_successor_and_root(self):
        #          m
        #        /   \
        #       f     u
        #      / \   / \
        #     c   h r   x
        #          / \
        #         o   t
        #          \
        #           p
        bst = BST()
        nodes = [
            ("m", 1),
            ("f", 2),
            ("u", 3),
            ("c", 4),
            ("h", 5),
            ("r", 6),
            ("x", 7),
            ("o", 8),
            ("t", 9),
            ("p", 10),
        ]
        for k, v in nodes:
            bst.insert(k, v)

        # Hapus root "m": successor adalah "o" (ujung kiri subtree kanan, punya anak kanan "p")
        self.assertTrue(bst.remove("m"))
        self.assertIsNone(bst.search("m"))
        self.assertEqual(bst.root.key, "o")
        self.assertEqual(bst.root.value, 8)
        self.assertEqual(len(bst), 9)
        self.assertEqual(
            bst.inorder(),
            [
                ("c", 4),
                ("f", 2),
                ("h", 5),
                ("o", 8),
                ("p", 10),
                ("r", 6),
                ("t", 9),
                ("u", 3),
                ("x", 7),
            ],
        )

        # Hapus root lagi saat successor adalah anak kanan langsung dari root
        bst2 = BST()
        for k, v in [("b", 1), ("a", 2), ("c", 3), ("d", 4)]:
            bst2.insert(k, v)
        self.assertTrue(bst2.remove("b"))
        self.assertEqual(bst2.root.key, "c")
        self.assertEqual(bst2.root.value, 3)
        self.assertEqual(bst2.inorder(), [("a", 2), ("c", 3), ("d", 4)])

    def test_inorder_and_height(self):
        bst = BST()
        self.assertEqual(bst.height(), 0)

        bst.insert("d", 4)
        self.assertEqual(bst.height(), 1)

        bst.insert("b", 2)
        bst.insert("f", 6)
        self.assertEqual(bst.height(), 2)

        bst.insert("a", 1)
        bst.insert("c", 3)
        bst.insert("e", 5)
        bst.insert("g", 7)
        self.assertEqual(bst.height(), 3)
        self.assertEqual(
            bst.inorder(),
            [("a", 1), ("b", 2), ("c", 3), ("d", 4), ("e", 5), ("f", 6), ("g", 7)],
        )

    def test_last_visited_tracking(self):
        bst = BST()
        bst.search("anything")
        self.assertEqual(bst.last_visited, 0)

        # Insert ke pohon kosong: belum ada node yang dibandingkan
        bst.insert("m", 1)
        self.assertEqual(bst.last_visited, 0)

        # Bandingkan dengan "m" (1x)
        bst.insert("f", 2)
        self.assertEqual(bst.last_visited, 1)

        # Bandingkan dengan "m" lalu "f" (2x)
        bst.insert("c", 3)
        self.assertEqual(bst.last_visited, 2)

        # Insert duplikat "c": bandingkan "m" -> "f" -> "c" (3x)
        self.assertFalse(bst.insert("c", 99))
        self.assertEqual(bst.last_visited, 3)

        # Search root: reset ke 0 lalu 1 perbandingan
        self.assertEqual(bst.search("m"), 1)
        self.assertEqual(bst.last_visited, 1)

        # Search daun terdalam: "m" -> "f" -> "c" (3x)
        self.assertEqual(bst.search("c"), 3)
        self.assertEqual(bst.last_visited, 3)

        # Search tidak ditemukan di cabang kanan "m": hanya bandingkan "m" (1x)
        self.assertIsNone(bst.search("z"))
        self.assertEqual(bst.last_visited, 1)

    def test_1000_sorted_names_no_recursion_error(self):
        bst = BST()
        total = 1000
        names = [f"item_{i:04d}.txt" for i in range(total)]

        for idx, name in enumerate(names):
            self.assertTrue(bst.insert(name, idx))

        self.assertEqual(len(bst), total)
        self.assertEqual(bst.height(), total)
        self.assertEqual(bst.search("item_0000.txt"), 0)
        self.assertEqual(bst.search("item_0999.txt"), 999)
        self.assertEqual(bst.last_visited, total)

        ordered = bst.inorder()
        self.assertEqual(len(ordered), total)
        self.assertEqual(ordered[0], ("item_0000.txt", 0))
        self.assertEqual(ordered[-1], ("item_0999.txt", 999))

        for name in names:
            self.assertTrue(bst.remove(name))
        self.assertEqual(len(bst), 0)
        self.assertEqual(bst.height(), 0)

    def test_2000_random_operations_against_sorted_list(self):
        rng = random.Random(2026)
        bst = BST()
        ref_list = []  # Menyimpan tuple (key, value) terurut naik
        key_pool = [f"node_{i:03d}" for i in range(150)]

        def find_index(arr, target_key):
            for idx, (k, _) in enumerate(arr):
                if k == target_key:
                    return idx
            return -1

        for step in range(2000):
            op = rng.choice(["insert", "search", "remove"])
            key = rng.choice(key_pool)

            if op == "insert":
                val = step
                idx = find_index(ref_list, key)
                res = bst.insert(key, val)
                if idx != -1:
                    self.assertFalse(res)
                else:
                    self.assertTrue(res)
                    ref_list.append((key, val))
                    ref_list.sort(key=lambda item: item[0])

            elif op == "search":
                idx = find_index(ref_list, key)
                expected = ref_list[idx][1] if idx != -1 else None
                self.assertEqual(bst.search(key), expected)

            else:  # remove
                idx = find_index(ref_list, key)
                res = bst.remove(key)
                if idx != -1:
                    self.assertTrue(res)
                    ref_list.pop(idx)
                else:
                    self.assertFalse(res)

            if step % 100 == 0:
                self.assertEqual(len(bst), len(ref_list))
                self.assertEqual(bst.inorder(), ref_list)

        self.assertEqual(len(bst), len(ref_list))
        self.assertEqual(bst.inorder(), ref_list)


if __name__ == "__main__":
    unittest.main()