import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_empty_lookup_raises_key_error_and_records_zero_comparisons(self):
        table = HashTable()

        with self.assertRaises(KeyError):
            table.get("missing")

        self.assertEqual(table.last_comparisons, 0)

    def test_insert_overwrites_an_existing_key(self):
        table = HashTable()

        table.insert("key", "first")
        table.insert("key", "updated")

        self.assertEqual(table.get("key"), "updated")
        self.assertEqual(len(table), 1)

    def test_colliding_keys_are_found_and_misses_count_each_node(self):
        table = HashTable(bucket_count=8, fixed_size=True)
        # "a", "i", and "q" share a bucket under the specified Horner hash.
        table.insert("a", 1)
        table.insert("i", 2)

        self.assertEqual(table.get("a"), 1)
        self.assertGreaterEqual(table.last_comparisons, 1)
        self.assertLessEqual(table.last_comparisons, 2)
        self.assertEqual(table.get("i"), 2)
        self.assertGreaterEqual(table.last_comparisons, 1)
        self.assertLessEqual(table.last_comparisons, 2)

        with self.assertRaises(KeyError):
            table.get("q")
        self.assertEqual(table.last_comparisons, 2)

    def test_table_resizes_only_after_load_factor_exceeds_point_75(self):
        table = HashTable()

        for value in range(6):
            table.insert(f"key-{value}", value)
        self.assertEqual(table.bucket_count, 8)

        table.insert("key-6", 6)

        self.assertEqual(table.bucket_count, 16)
        for value in range(7):
            with self.subTest(value=value):
                self.assertEqual(table.get(f"key-{value}"), value)

    def test_fixed_size_table_does_not_resize(self):
        table = HashTable(bucket_count=4, fixed_size=True)

        for value in range(10):
            table.insert(f"key-{value}", value)

        self.assertEqual(table.bucket_count, 4)
        for value in range(10):
            with self.subTest(value=value):
                self.assertEqual(table.get(f"key-{value}"), value)

    def test_none_max_load_disables_resizing(self):
        table = HashTable(bucket_count=4, max_load=None)

        for value in range(10):
            table.insert(f"key-{value}", value)

        self.assertEqual(table.bucket_count, 4)
        for value in range(10):
            with self.subTest(value=value):
                self.assertEqual(table.get(f"key-{value}"), value)


if __name__ == "__main__":
    unittest.main()
