"""Reference calculation for the registered pendulum protocol."""
import csv
import json
import math
import statistics
import sys
from pathlib import Path


def reference(directory):
    prediction = 2 * math.pi * math.sqrt(0.236 / 9.799)
    medians = []
    runs = []
    for filename in sorted(directory.glob("*.csv")):
        with filename.open() as stream:
            peaks = [(float(r["time"]), float(r["angle"])) for r in csv.DictReader(stream)
                     if int(r["is_peak"]) == 1 and float(r["angle"]) > 0]
        amplitudes = [a for _, a in peaks[:-1]]
        periods = [b[0] - a[0] for a, b in zip(peaks, peaks[1:])]
        median = statistics.median(periods)
        medians.append(median)
        gap = abs(median - prediction)
        if gap + 0.01 <= 0.01 * prediction:
            classification = "within"
        elif gap - 0.01 > 0.01 * prediction:
            classification = "outside"
        else:
            classification = "inconclusive"
        runs.append(dict(file=filename.name, periods=len(periods), amplitude_rad=[min(amplitudes), max(amplitudes)],
                         median_s=median, discrepancy_pct=100 * (median / prediction - 1), outcome=classification))
    return dict(prediction_s=prediction, resolution_s=0.01, median_range_s=[min(medians), max(medians)], runs=runs)


if __name__ == "__main__":
    print(json.dumps(reference(Path(sys.argv[1])), allow_nan=False))
