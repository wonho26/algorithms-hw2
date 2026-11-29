import unittest

from experiments.linear_probing_experiment import (
    TARGET_LOAD_FACTORS,
    _mean_unsuccessful_probes,
    run_experiment,
)
from src.hash_table import LinearProbingHashTable


class LinearProbingExperimentTests(unittest.TestCase):
    def test_linear_failure_probe_count_includes_the_terminating_empty_slot(self):
        table = LinearProbingHashTable(bucket_count=8, fixed_size=True)
        for key in ("g", "o", "w"):
            table.insert(key, key)

        measured = _mean_unsuccessful_probes(table, ("?",))

        self.assertEqual(measured, 4)
        self.assertEqual(table.last_comparisons, 3)
        self.assertEqual(table.last_probes, 4)

    def test_experiment_compares_both_tables_at_each_requested_load(self):
        results = run_experiment(bucket_count=101, miss_samples=37, seed=42)

        self.assertEqual(
            tuple(result["target_alpha"] for result in results),
            TARGET_LOAD_FACTORS,
        )
        self.assertEqual(len(results), 9)

        for result in results:
            with self.subTest(alpha=result["target_alpha"]):
                self.assertEqual(result["item_count"], round(101 * result["target_alpha"]))
                self.assertEqual(result["bucket_count"], 101)
                self.assertGreater(
                    result["linear_success_slots_checked_measured"],
                    0,
                )
                self.assertGreater(
                    result["linear_failure_slots_checked_measured"],
                    0,
                )
                self.assertGreater(
                    result["chaining_success_node_comparisons_measured"],
                    0,
                )
                self.assertGreater(
                    result["chaining_failure_node_comparisons_measured"],
                    0,
                )
                self.assertAlmostEqual(
                    result["linear_success_theory"],
                    0.5 * (1 + 1 / (1 - result["actual_alpha"])),
                )
                self.assertAlmostEqual(
                    result["linear_failure_theory"],
                    0.5 * (1 + 1 / (1 - result["actual_alpha"]) ** 2),
                )


if __name__ == "__main__":
    unittest.main()
