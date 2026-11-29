"""Compare separate chaining and linear probing across load factors."""

import csv
import random
from pathlib import Path

from src.hash_table import HashTable, LinearProbingHashTable


BUCKET_COUNT = 4093
SEED = 20261129
TARGET_LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
RESULTS_PATH = Path(__file__).with_name("linear_probing_results.csv")
GRAPH_PATH = Path(__file__).with_name("linear_probing_results.svg")


def _random_urls(rng, count):
    return [
        f"https://{rng.getrandbits(64):016x}.example/"
        f"{rng.getrandbits(64):016x}/{index}"
        for index in range(count)
    ]


def _random_misses(rng, count):
    return [
        f"https://{rng.getrandbits(64):016x}.example/miss/{index}"
        for index in range(count)
    ]


def _mean_successful_comparisons(table, keys):
    comparisons = 0
    for key in keys:
        table.get(key)
        comparisons += table.last_comparisons
    return comparisons / len(keys)


def _mean_unsuccessful_comparisons(table, keys):
    comparisons = 0
    for key in keys:
        try:
            table.get(key)
        except KeyError:
            comparisons += table.last_comparisons
        else:
            raise RuntimeError(f"generated unsuccessful probe exists: {key}")
    return comparisons / len(keys)


def _mean_successful_probes(table, keys):
    probes = 0
    for key in keys:
        table.get(key)
        probes += table.last_probes
    return probes / len(keys)


def _mean_unsuccessful_probes(table, keys):
    probes = 0
    for key in keys:
        try:
            table.get(key)
        except KeyError:
            probes += table.last_probes
        else:
            raise RuntimeError(f"generated unsuccessful probe exists: {key}")
    return probes / len(keys)


def run_experiment(
    bucket_count=BUCKET_COUNT,
    miss_samples=None,
    seed=SEED,
):
    """Measure both tables using the same keys, size, and load factors."""
    if not isinstance(bucket_count, int) or isinstance(bucket_count, bool):
        raise TypeError("bucket_count must be an integer")
    if bucket_count < 10:
        raise ValueError("bucket_count must be at least 10")
    if miss_samples is None:
        miss_samples = bucket_count
    if not isinstance(miss_samples, int) or isinstance(miss_samples, bool):
        raise TypeError("miss_samples must be an integer")
    if miss_samples <= 0:
        raise ValueError("miss_samples must be positive")

    rng = random.Random(seed)
    max_entries = round(bucket_count * TARGET_LOAD_FACTORS[-1])
    urls = _random_urls(rng, max_entries)
    results = []

    for target_alpha in TARGET_LOAD_FACTORS:
        item_count = round(bucket_count * target_alpha)
        inserted_urls = urls[:item_count]
        misses = _random_misses(rng, miss_samples)
        chaining_table = HashTable(bucket_count=bucket_count, max_load=None)
        linear_table = LinearProbingHashTable(
            bucket_count=bucket_count,
            max_load=None,
        )
        for url in inserted_urls:
            chaining_table.insert(url, None)
            linear_table.insert(url, None)

        actual_alpha = len(chaining_table) / bucket_count
        linear_success_theory = 0.5 * (
            1 + 1 / (1 - actual_alpha)
        )
        linear_failure_theory = 0.5 * (
            1 + 1 / (1 - actual_alpha) ** 2
        )
        results.append(
            {
                "target_alpha": target_alpha,
                "bucket_count": bucket_count,
                "item_count": item_count,
                "actual_alpha": actual_alpha,
                "chaining_success_node_comparisons_measured": _mean_successful_comparisons(
                    chaining_table,
                    inserted_urls,
                ),
                "chaining_success_theory": 1 + actual_alpha / 2,
                "chaining_failure_node_comparisons_measured": _mean_unsuccessful_comparisons(
                    chaining_table,
                    misses,
                ),
                "chaining_failure_theory": actual_alpha,
                "linear_success_slots_checked_measured": _mean_successful_probes(
                    linear_table,
                    inserted_urls,
                ),
                "linear_success_theory": linear_success_theory,
                "linear_failure_slots_checked_measured": _mean_unsuccessful_probes(
                    linear_table,
                    misses,
                ),
                "linear_failure_theory": linear_failure_theory,
            }
        )

    return results


def _write_csv(results):
    fieldnames = [
        "target_alpha",
        "bucket_count",
        "item_count",
        "actual_alpha",
        "chaining_success_node_comparisons_measured",
        "chaining_success_theory",
        "chaining_failure_node_comparisons_measured",
        "chaining_failure_theory",
        "linear_success_slots_checked_measured",
        "linear_success_theory",
        "linear_failure_slots_checked_measured",
        "linear_failure_theory",
    ]
    with RESULTS_PATH.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=fieldnames,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(results)


def _write_svg(results):
    width, height = 1000, 620
    plot_top, plot_height = 80, 340
    panel_width = 440
    panel_lefts = (55, 535)
    panels = (
        (
            "Successful search: chaining nodes / linear slots checked",
            "success",
            (
                (
                    "chaining_success_node_comparisons_measured",
                    "Chaining nodes measured",
                    "#1769aa",
                    False,
                ),
                ("chaining_success_theory", "Chaining nodes theory", "#1769aa", True),
                (
                    "linear_success_slots_checked_measured",
                    "Linear slots measured",
                    "#2a9d8f",
                    False,
                ),
                ("linear_success_theory", "Linear slots theory", "#2a9d8f", True),
            ),
        ),
        (
            "Unsuccessful search: chaining nodes / linear slots checked",
            "failure",
            (
                (
                    "chaining_failure_node_comparisons_measured",
                    "Chaining nodes measured",
                    "#d1495b",
                    False,
                ),
                ("chaining_failure_theory", "Chaining nodes theory", "#d1495b", True),
                (
                    "linear_failure_slots_checked_measured",
                    "Linear slots measured",
                    "#f4a261",
                    False,
                ),
                ("linear_failure_theory", "Linear slots theory", "#f4a261", True),
            ),
        ),
    )
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Measured and theoretical hash table search costs</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="30" text-anchor="middle" '
        'font-family="sans-serif" font-size="20">'
        "Hash-table search cost by load factor</text>",
    ]

    for title, metric, series in panels:
        left = panel_lefts[0 if metric == "success" else 1]
        plot_left = left + 40
        plot_width = panel_width - 55
        max_y = max(
            result[key]
            for result in results
            for key, _, _, _ in series
        )
        max_y = max(1, max_y * 1.08)

        def x_position(alpha):
            return plot_left + (alpha - 0.1) / 0.8 * plot_width

        def y_position(value):
            return plot_top + (max_y - value) / max_y * plot_height

        elements.append(
            f'<text x="{left + panel_width / 2}" y="60" '
            'text-anchor="middle" font-family="sans-serif" font-size="15">'
            f"{title}</text>"
        )
        for tick in range(9):
            alpha = 0.1 + tick / 10
            x = x_position(alpha)
            elements.extend(
                (
                    f'<line x1="{x:.2f}" y1="{plot_top}" '
                    f'x2="{x:.2f}" y2="{plot_top + plot_height}" '
                    'stroke="#dddddd"/>',
                    f'<text x="{x:.2f}" y="{plot_top + plot_height + 20}" '
                    'text-anchor="middle" font-family="sans-serif" '
                    'font-size="11">'
                    f"{alpha:.1f}</text>",
                )
            )
        for tick in range(5):
            value = max_y * tick / 4
            y = y_position(value)
            elements.extend(
                (
                    f'<line x1="{plot_left}" y1="{y:.2f}" '
                    f'x2="{plot_left + plot_width}" y2="{y:.2f}" '
                    'stroke="#dddddd"/>',
                    f'<text x="{plot_left - 7}" y="{y + 4:.2f}" '
                    'text-anchor="end" font-family="sans-serif" '
                    'font-size="11">'
                    f"{value:.1f}</text>",
                )
            )
        for key, label, color, theory in series:
            points = " ".join(
                f'{x_position(result["actual_alpha"]):.2f},'
                f'{y_position(result[key]):.2f}'
                for result in results
            )
            dash = ' stroke-dasharray="6 4"' if theory else ""
            elements.append(
                f'<polyline points="{points}" fill="none" stroke="{color}" '
                f'stroke-width="2"{dash}/>'
            )
        for index in range(2):
            y = plot_top + plot_height + 52 + index * 24
            for column in range(2):
                series_index = index * 2 + column
                _, label, color, theory = series[series_index]
                x = left + column * 225
                dash = ' stroke-dasharray="6 4"' if theory else ""
                elements.extend(
                    (
                        f'<line x1="{x}" y1="{y}" x2="{x + 24}" y2="{y}" '
                        f'stroke="{color}" stroke-width="2"{dash}/>',
                        f'<text x="{x + 30}" y="{y + 4}" '
                        'font-family="sans-serif" font-size="10">'
                        f"{label}</text>",
                    )
                )
    elements.extend(
        (
            f'<text x="{width / 2}" y="{height - 15}" '
            'text-anchor="middle" font-family="sans-serif" font-size="13">'
            "Load factor (alpha)</text>",
            "</svg>",
        )
    )
    GRAPH_PATH.write_text("\n".join(elements) + "\n", encoding="utf-8")


def _print_table(results):
    print(
        "alpha  n      chaining success nodes measured/theory  "
        "chaining failure nodes measured/theory  "
        "linear success slots measured/theory  "
        "linear failure slots measured/theory"
    )
    for result in results:
        print(
            f'{result["actual_alpha"]:5.2f}  '
            f'{result["item_count"]:5d}  '
            f'{result["chaining_success_node_comparisons_measured"]:7.3f}/'
            f'{result["chaining_success_theory"]:7.3f}  '
            f'{result["chaining_failure_node_comparisons_measured"]:7.3f}/'
            f'{result["chaining_failure_theory"]:7.3f}  '
            f'{result["linear_success_slots_checked_measured"]:7.3f}/'
            f'{result["linear_success_theory"]:7.3f}  '
            f'{result["linear_failure_slots_checked_measured"]:7.3f}/'
            f'{result["linear_failure_theory"]:7.3f}'
        )


def main():
    results = run_experiment()
    _write_csv(results)
    _write_svg(results)
    _print_table(results)
    print(f"\nCSV: {RESULTS_PATH}")
    print(f"SVG: {GRAPH_PATH}")


if __name__ == "__main__":
    main()
