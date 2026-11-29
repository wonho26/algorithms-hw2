"""Measure separate-chaining probe counts across hash-table load factors."""

import csv
import random
from pathlib import Path

from src.hash_table import HashTable


BUCKET_COUNT = 4093
SEED = 20261129
MISS_SAMPLES = BUCKET_COUNT
RESULTS_PATH = Path(__file__).with_name("results.csv")
GRAPH_PATH = Path(__file__).with_name("results.svg")


def _random_urls(rng, count):
    return [
        f"https://{rng.getrandbits(64):016x}.example/"
        f"{rng.getrandbits(64):016x}/{index}"
        for index in range(count)
    ]


def _mean_successful_comparisons(table, urls):
    comparisons = 0
    for url in urls:
        table.get(url)
        comparisons += table.last_comparisons
    return comparisons / len(urls)


def _mean_unsuccessful_comparisons(table, rng):
    comparisons = 0
    for index in range(MISS_SAMPLES):
        url = (
            f"https://{rng.getrandbits(64):016x}.example/"
            f"miss/{index}/{rng.getrandbits(64):016x}"
        )
        try:
            table.get(url)
        except KeyError:
            comparisons += table.last_comparisons
        else:
            raise RuntimeError(f"generated unsuccessful probe exists: {url}")
    return comparisons / MISS_SAMPLES


def _measure(rng):
    target_alphas = [step / 4 for step in range(1, 17)]
    max_entries = round(BUCKET_COUNT * target_alphas[-1])
    urls = _random_urls(rng, max_entries)
    results = []

    for target_alpha in target_alphas:
        item_count = round(BUCKET_COUNT * target_alpha)
        inserted_urls = urls[:item_count]
        table = HashTable(bucket_count=BUCKET_COUNT, max_load=None)
        for url in inserted_urls:
            table.insert(url, None)

        actual_alpha = len(table) / table.bucket_count
        successful_measured = _mean_successful_comparisons(
            table,
            inserted_urls,
        )
        unsuccessful_measured = _mean_unsuccessful_comparisons(table, rng)
        results.append(
            {
                "target_alpha": target_alpha,
                "item_count": item_count,
                "actual_alpha": actual_alpha,
                "successful_measured": successful_measured,
                "successful_theory": 1 + actual_alpha / 2,
                "unsuccessful_measured": unsuccessful_measured,
                "unsuccessful_theory": actual_alpha,
            }
        )

    return results


def _write_csv(results):
    fieldnames = [
        "target_alpha",
        "item_count",
        "actual_alpha",
        "successful_measured",
        "successful_theory",
        "unsuccessful_measured",
        "unsuccessful_theory",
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
    width, height = 900, 560
    left, right, top, bottom = 80, 30, 45, 80
    plot_width = width - left - right
    plot_height = height - top - bottom
    max_y = max(
        result[key]
        for result in results
        for key in (
            "successful_measured",
            "successful_theory",
            "unsuccessful_measured",
            "unsuccessful_theory",
        )
    )
    max_y = max(1, max_y * 1.08)

    def x_position(alpha):
        return left + alpha / 4 * plot_width

    def y_position(value):
        return top + (max_y - value) / max_y * plot_height

    series = (
        ("successful_measured", "Successful measured", "#1769aa"),
        ("successful_theory", "Successful theory", "#1769aa"),
        ("unsuccessful_measured", "Unsuccessful measured", "#d1495b"),
        ("unsuccessful_theory", "Unsuccessful theory", "#d1495b"),
    )
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Average hash-table probe counts by load factor</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="25" text-anchor="middle" '
        'font-family="sans-serif" font-size="18">'
        "Average node comparisons by load factor</text>",
    ]

    for tick in range(5):
        alpha = tick
        x = x_position(alpha)
        elements.extend(
            (
                f'<line x1="{x:.2f}" y1="{top}" x2="{x:.2f}" '
                f'y2="{top + plot_height}" stroke="#dddddd"/>',
                f'<text x="{x:.2f}" y="{top + plot_height + 22}" '
                f'text-anchor="middle" font-family="sans-serif" '
                f'font-size="12">{alpha}</text>',
            )
        )

    y_ticks = 5
    for tick in range(y_ticks + 1):
        value = max_y * tick / y_ticks
        y = y_position(value)
        elements.extend(
            (
                f'<line x1="{left}" y1="{y:.2f}" '
                f'x2="{left + plot_width}" y2="{y:.2f}" '
                'stroke="#dddddd"/>',
                f'<text x="{left - 10}" y="{y + 4:.2f}" '
                f'text-anchor="end" font-family="sans-serif" '
                f'font-size="12">{value:.1f}</text>',
            )
        )

    elements.extend(
        (
            f'<text x="{left + plot_width / 2}" y="{height - 25}" '
            'text-anchor="middle" font-family="sans-serif" '
            'font-size="14">Load factor (alpha)</text>',
            f'<text x="20" y="{top + plot_height / 2}" '
            f'transform="rotate(-90 20 {top + plot_height / 2})" '
            'text-anchor="middle" font-family="sans-serif" '
            'font-size="14">Average node comparisons</text>',
        )
    )

    for series_index, (key, label, color) in enumerate(series):
        points = " ".join(
            f'{x_position(result["actual_alpha"]):.2f},'
            f'{y_position(result[key]):.2f}'
            for result in results
        )
        dash = ' stroke-dasharray="7 5"' if "theory" in key else ""
        elements.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2"{dash}/>'
        )
        legend_x = left + (series_index % 2) * 340
        legend_y = height - 58 + (series_index // 2) * 20
        elements.extend(
            (
                f'<line x1="{legend_x}" y1="{legend_y}" '
                f'x2="{legend_x + 28}" y2="{legend_y}" stroke="{color}" '
                f'stroke-width="2"{dash}/>',
                f'<text x="{legend_x + 35}" y="{legend_y + 4}" '
                f'font-family="sans-serif" font-size="12">{label}</text>',
            )
        )
    elements.append("</svg>")
    GRAPH_PATH.write_text("\n".join(elements) + "\n", encoding="utf-8")


def _print_table(results):
    print(
        "alpha  n      success measured/theory  "
        "failure measured/theory"
    )
    for result in results:
        print(
            f'{result["actual_alpha"]:5.2f}  '
            f'{result["item_count"]:5d}  '
            f'{result["successful_measured"]:8.3f} / '
            f'{result["successful_theory"]:7.3f}       '
            f'{result["unsuccessful_measured"]:8.3f} / '
            f'{result["unsuccessful_theory"]:7.3f}'
        )


def main():
    rng = random.Random(SEED)
    results = _measure(rng)
    _write_csv(results)
    _write_svg(results)
    _print_table(results)
    print(f"\nCSV: {RESULTS_PATH}")
    print(f"SVG: {GRAPH_PATH}")


if __name__ == "__main__":
    main()
