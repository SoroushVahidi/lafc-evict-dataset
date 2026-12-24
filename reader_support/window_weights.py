"""Summarize a supplied roster with one row per window, including undefined windows."""
import argparse
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def summarize(path):
    seen = set()
    families = defaultdict(list)
    mass = Decimal(0)
    total = 0
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["family", "window", "strict", "gap_pp"]:
            raise ValueError("Expected family,window,strict,gap_pp in that order")
        for row in reader:
            family, window = row["family"], row["window"]
            if not family or not window or (family, window) in seen:
                raise ValueError("Missing or duplicate window key")
            seen.add((family, window))
            strict = int(row["strict"])
            if strict < 0 or (strict == 0) != (row["gap_pp"] == ""):
                raise ValueError("Zero support requires an empty gap; positive support requires a gap")
            if strict:
                gap = Decimal(row["gap_pp"])
                if not gap.is_finite() or abs(gap) > 100:
                    raise ValueError("Expected a finite percentage-point difference in [-100, 100]")
                families[family].append(gap)
                mass += strict * gap
                total += strict
    if not total:
        raise ValueError("No strict comparisons")
    family_mean = sum(sum(xs) / len(xs) for xs in families.values()) / len(families)
    return mass / total, family_mean, len(families)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roster", type=Path)
    args = parser.parse_args()
    pooled, equal, informative = summarize(args.roster)
    print(f"pooled {pooled:+.4f} pp; equal-family {equal:+.4f} pp; informative families {informative}")
