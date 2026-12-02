"""Measure full periods from consecutive marked, positive turning points."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys


def analyze(data):
    model = math.tau * math.sqrt(0.236 / 9.799)
    sample_step = 0.01
    runs = []
    for filename in sorted(data.glob("*.csv")):
        times, angles = [], []
        with filename.open() as f:
            for row in csv.DictReader(f):
                if row["is_peak"] == "1" and float(row["angle"]) > 0:
                    times.append(float(row["time"]))
                    angles.append(float(row["angle"]))
        periods = [end - start for start, end in zip(times, times[1:])]
        center = median(periods)
        lower, upper = center - sample_step, center + sample_step
        minimum, maximum = model * 0.99, model * 1.01
        outcome = "inconclusive"
        if minimum <= lower and upper <= maximum:
            outcome = "within"
        elif upper < minimum or lower > maximum:
            outcome = "outside"
        runs.append({"file": filename.name, "periods": len(periods),
                     "amplitude_rad": [min(angles[:-1]), max(angles[:-1])], "median_s": center,
                     "discrepancy_pct": 100 * (center - model) / model, "outcome": outcome})
    centers = [r["median_s"] for r in runs]
    return {"prediction_s": model, "resolution_s": sample_step,
            "median_range_s": [min(centers), max(centers)], "runs": runs}


if __name__ == "__main__":
    print(json.dumps(analyze(Path(sys.argv[1])), indent=2, allow_nan=False))
