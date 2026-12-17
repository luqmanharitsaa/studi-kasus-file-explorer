import random
import unittest
from explorer.btree import BTree, BTreeNode, _find_pos


class TestBTree(unittest.TestCase):
    def _validate_btree(self, tree: BTree) -> int:
        if tree.root is None:
            return 0

        min_keys = (tree.order + 1) // 2 - 1
        max_keys = tree.order - 1
        leaf_depths = []
        total_nodes = 0

        def dfs(node: BTreeNode, depth: int, is_root: bool):
            nonlocal total_nodes
            total_nodes += 1

            num_keys = len(node.keys)
            self.assertEqual(len(node.values), num_keys)
            self.assertEqual(len(node.deleted), num_keys)
            self.assertLessEqual(num_keys, max_keys)

            if is_root:
                self.assertGreaterEqual(num_keys, 1)
            else:
                self.assertGreaterEqual(num_keys, min_keys)

            for i in range(num_keys - 1):
                self.assertLess(node.keys[i], node.keys[i + 1])

            if len(node.children) == 0:
                leaf_depths.append(depth)
            else:
                self.assertEqual(len(node.children), num_keys + 1)
                for idx, child in enumerate(node.children):
                    if idx > 0:
                        self.assertGreater(child.keys[0], node.keys[idx - 1])
                    if idx < num_keys:
                        self.assertLess(child.keys[-1], node.keys[idx])
                    dfs(child, depth + 1, False)

        dfs(tree.root, 0, True)
        self.assertEqual(len(set(leaf_depths)), 1)
        return total_nodes

    def test_find_pos(self):
        keys = [(10, 1), (20, 2), (20, 5), (30, 3)]
        self.assertEqual(_find_pos(keys, (5, 0)), 0)
        self.assertEqual(_find_pos(keys, (10, 1)), 0)
        self.assertEqual(_find_pos(keys, (20, 3)), 2)
        self.assertEqual(_find_pos(keys, (20, 5)), 2)
        self.assertEqual(_find_pos(keys, (40, 1)), 4)

    def test_order_3_root_split(self):
        tree = BTree(order=3)
        tree.insert((10, 1), "node_1")
        tree.insert((20, 2), "node_2")
        tree.insert((30, 3), "node_3")

        self.assertEqual(len(tree), 3)
        self.assertEqual(tree.root.keys, [(20, 2)])
        self.assertEqual(tree.root.values, ["node_2"])
        self.assertEqual(len(tree.root.children), 2)
        self.assertEqual(tree.root.children[0].keys, [(10, 1)])
        self.assertEqual(tree.root.children[1].keys, [(30, 3)])
        self._validate_btree(tree)

    def test_btree_invariants_across_orders(self):
        rng = random.Random(42)
        orders = [3, 4, 5, 16, 128]

        for order in orders:
            with self.subTest(order=order):
                tree = BTree(order=order)
                items = [(rng.randint(0, 500), i) for i in range(400)]
                rng.shuffle(items)

                for key in items:
                    tree.insert(key, f"val_{key[0]}_{key[1]}")

                self.assertEqual(len(tree), len(items))
                self._validate_btree(tree)

    def test_range_search_matches_list_filter(self):
        rng = random.Random(123)
        tree = BTree(order=5)
        records = []

        for node_id in range(1, 301):
            size = rng.randint(0, 100)
            key = (size, node_id)
            val = f"file_{node_id}"
            tree.insert(key, val)
            records.append((key, val))

        records.sort(key=lambda item: item[0])

        test_ranges = [
            ((0, 0), (100, 999)),
            ((10, 0), (25, 999)),
            ((50, 1), (50, 300)),
            ((75, 10), (75, 10)),
            ((200, 0), (300, 0)),
            ((40, 0), (30, 0)),
        ]

        for lo, hi in test_ranges:
            expected = [val for key, val in records if lo <= key <= hi]
            actual = tree.range_search(lo, hi)
            self.assertEqual(actual, expected)

    def test_lazy_delete_and_reinsert(self):
        tree = BTree(order=4)
        for i in range(1, 21):
            tree.insert((i * 10, i), f"item_{i}")

        self.assertEqual(len(tree), 20)

        # Hapus beberapa key
        self.assertTrue(tree.delete((50, 5)))
        self.assertTrue(tree.delete((120, 12)))
        self.assertEqual(len(tree), 18)

        # Hapus ulang key yang sudah dihapus atau tidak ada
        self.assertFalse(tree.delete((50, 5)))
        self.assertFalse(tree.delete((999, 99)))
        self.assertEqual(len(tree), 18)

        # Pastikan key yang dihapus tidak muncul di range_search
        res = tree.range_search((40, 1), (130, 20))
        self.assertNotIn("item_5", res)
        self.assertNotIn("item_12", res)
        self.assertEqual(len(res), 8)

        # Insert ulang key yang tadinya lazy-deleted
        tree.insert((50, 5), "item_5_restored")
        self.assertEqual(len(tree), 19)
        res_after = tree.range_search((40, 1), (60, 20))
        self.assertEqual(res_after, ["item_4", "item_5_restored", "item_6"])

        # Timpa key aktif tanpa menambah count
        tree.insert((60, 6), "item_6_updated")
        self.assertEqual(len(tree), 19)
        self.assertEqual(
            tree.range_search((60, 6), (60, 6)),
            ["item_6_updated"],
        )
        self._validate_btree(tree)

    def test_narrow_range_search_last_visited(self):
        tree = BTree(order=16)
        for i in range(1, 1001):
            tree.insert((i * 10, i), f"file_{i}")

        total_nodes = self._validate_btree(tree)
        result = tree.range_search((5000, 500), (5010, 501))

        self.assertEqual(result, ["file_500", "file_501"])
        self.assertGreater(tree.last_visited, 0)
        self.assertLess(tree.last_visited, total_nodes // 4)


if __name__ == "__main__":
    unittest.main()
    