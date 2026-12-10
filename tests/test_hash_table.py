import unittest
from explorer.hash_table import HashTable


class TestHashTable(unittest.TestCase):
    def test_basic_put_get_remove(self):
        ht = HashTable()
        ht.put("a", 10)
        ht.put("b", 20)
        ht.put("c", 30)

        self.assertEqual(len(ht), 3)
        self.assertTrue(ht.contains("a"))
        self.assertTrue(ht.contains("b"))
        self.assertFalse(ht.contains("z"))

        self.assertEqual(ht.get("a"), 10)
        self.assertEqual(ht.get("b"), 20)
        self.assertEqual(ht.get("c"), 30)
        self.assertIsNone(ht.get("z"))

        self.assertTrue(ht.remove("b"))
        self.assertEqual(len(ht), 2)
        self.assertFalse(ht.contains("b"))
        self.assertIsNone(ht.get("b"))
        self.assertFalse(ht.remove("b"))
        self.assertEqual(len(ht), 2)

    def test_overwrite_existing_key(self):
        ht = HashTable(capacity=8)
        for i in range(6):
            ht.put(f"key_{i}", i)

        self.assertEqual(len(ht), 6)
        self.assertEqual(ht.capacity, 8)

        # Timpa key yang sudah ada saat load factor tepat 0.75
        ht.put("key_2", 999)
        self.assertEqual(ht.get("key_2"), 999)
        self.assertEqual(len(ht), 6)
        self.assertEqual(ht.capacity, 8)

    def test_forced_collision_and_chain_removal(self):
        ht = HashTable(capacity=8, hash_fn=lambda k: 0)
        ht.put("first", 1)
        ht.put("second", 2)
        ht.put("third", 3)
        ht.put("fourth", 4)

        self.assertEqual(len(ht), 4)
        self.assertEqual(len(ht.buckets[0]), 4)

        # Hapus elemen di tengah chain
        self.assertTrue(ht.remove("second"))
        self.assertEqual(len(ht), 3)
        self.assertIsNone(ht.get("second"))
        self.assertEqual(ht.get("first"), 1)
        self.assertEqual(ht.get("third"), 3)
        self.assertEqual(ht.get("fourth"), 4)

        # Hapus elemen di awal chain
        self.assertTrue(ht.remove("first"))
        self.assertEqual(len(ht), 2)
        self.assertIsNone(ht.get("first"))
        self.assertEqual(ht.get("third"), 3)
        self.assertEqual(ht.get("fourth"), 4)

        # Hapus elemen di akhir chain
        self.assertTrue(ht.remove("fourth"))
        self.assertEqual(len(ht), 1)
        self.assertIsNone(ht.get("fourth"))
        self.assertEqual(ht.get("third"), 3)

    def test_load_factor_threshold(self):
        ht = HashTable(capacity=8)

        # Tepat 0.75 (6 / 8) -> belum resize
        for i in range(6):
            ht.put(f"item_{i}", i * 10)
        self.assertEqual(len(ht), 6)
        self.assertEqual(ht.capacity, 8)

        # Lewat 0.75 (7 / 8 = 0.875) -> trigger resize ke 16
        ht.put("item_6", 60)
        self.assertEqual(len(ht), 7)
        self.assertEqual(ht.capacity, 16)

        for i in range(7):
            self.assertEqual(ht.get(f"item_{i}"), i * 10)

    def test_insert_and_remove_1000_keys(self):
        ht = HashTable()

        for i in range(1000):
            ht.put(f"node_{i}", i)

        self.assertEqual(len(ht), 1000)
        for i in range(1000):
            self.assertTrue(ht.contains(f"node_{i}"))
            self.assertEqual(ht.get(f"node_{i}"), i)

        for i in range(1000):
            self.assertTrue(ht.remove(f"node_{i}"))

        self.assertEqual(len(ht), 0)
        for i in range(1000):
            self.assertFalse(ht.contains(f"node_{i}"))
            self.assertIsNone(ht.get(f"node_{i}"))


if __name__ == "__main__":
    unittest.main()