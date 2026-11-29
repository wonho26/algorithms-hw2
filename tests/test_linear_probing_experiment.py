import unittest

from experiments.linear_probing_experiment import (
    TARGET_LOAD_FACTORS,
    run_experiment,
)


class LinearProbingExperimentTests(unittest.TestCase):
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
                self.assertGreater(result["linear_success_measured"], 0)
                self.assertGreater(result["linear_failure_measured"], 0)
                self.assertAlmostEqual(
                    result["linear_success_theory"],
                    0.5 * (1 + 1 / (1 - result["actual_alpha"])),
                )
                self.assertAlmostEqual(
                    result["linear_failure_theory"],
                    0.5 * (1 + 1 / (1 - result["actual_alpha"]) ** 2) - 1,
                )


if __name__ == "__main__":
    unittest.main()
