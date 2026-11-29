import unittest

from src.hash_table import LinearProbingHashTable


class LinearProbingHashTableTests(unittest.TestCase):
    def test_empty_lookup_has_no_key_comparisons(self):
        table = LinearProbingHashTable()

        with self.assertRaises(KeyError):
            table.get("missing")

        self.assertEqual(table.last_comparisons, 0)

    def test_insert_overwrites_an_existing_key(self):
        table = LinearProbingHashTable()

        table.insert("key", "first")
        table.insert("key", "updated")

        self.assertEqual(table.get("key"), "updated")
        self.assertEqual(len(table), 1)

    def test_probe_wraps_from_last_slot_to_zero(self):
        table = LinearProbingHashTable(bucket_count=8, fixed_size=True)
        table.insert("g", "last")
        table.insert("o", "zero")
        table.insert("w", "one")

        self.assertEqual(
            tuple(tuple(entry[0] for entry in bucket) for bucket in table.iter_buckets()),
            (("o",), ("w",), (), (), (), (), (), ("g",)),
        )
        self.assertEqual(table.get("w"), "one")
        self.assertEqual(table.last_comparisons, 3)

        with self.assertRaises(KeyError):
            table.get("?")
        self.assertEqual(table.last_comparisons, 3)
        self.assertEqual(table.last_probes, 4)

    def test_full_fixed_table_updates_but_rejects_a_new_key(self):
        table = LinearProbingHashTable(bucket_count=3, fixed_size=True)
        for key in ("a", "b", "c"):
            table.insert(key, key)

        table.insert("b", "updated")
        self.assertEqual(table.get("b"), "updated")

        with self.assertRaises(OverflowError):
            table.insert("d", "new")

        self.assertEqual(len(table), 3)

    def test_resizing_preserves_entries_and_fixed_size_is_respected(self):
        table = LinearProbingHashTable()
        for value in range(6):
            table.insert(f"key-{value}", value)

        self.assertEqual(table.bucket_count, 8)
        table.insert("key-6", 6)
        self.assertEqual(table.bucket_count, 16)
        for value in range(7):
            self.assertEqual(table.get(f"key-{value}"), value)

        fixed_table = LinearProbingHashTable(bucket_count=4, fixed_size=True)
        for value in range(4):
            fixed_table.insert(f"key-{value}", value)
        self.assertEqual(fixed_table.bucket_count, 4)

    def test_none_max_load_disables_resizing(self):
        table = LinearProbingHashTable(bucket_count=10, max_load=None)

        for value in range(9):
            table.insert(f"key-{value}", value)

        self.assertEqual(table.bucket_count, 10)


if __name__ == "__main__":
    unittest.main()
