# Does the small-angle prediction agree with the measured pendulum periods?

This demonstration uses the three air-only runs at length 0.236 m from Xu and colleagues. Their rotary sensor records a damped *physical* pendulum at 0.01 s intervals. The comparison treats the reported length as the length of an ideal simple pendulum and uses the authors’ local gravity of 9.799 m/s². Timing resolution, damping and effective length limit interpretation. [Experiment, methods and data](https://github.com/EnzeXu/Damped_Pendulum_Dataset/tree/cbf82673641ecd65e902ad5c38a048387649a2a0)

## Registered procedure

Read the three CSVs in filename order. Keep rows with `is_peak == 1` and positive angle. Take differences of successive retained timestamps as full periods. Associate each period with the angle in radians at the start of that interval. For each run report the period count, amplitude range, median period and signed relative discrepancy from `2π√(L/g)` as a percentage of the prediction. Report the range of the three medians and the sampling interval.

For the 1% criterion use the absolute median discrepancy. Classify a run as within or outside only if the entire median ±0.01 s timing sensitivity interval falls on that side of the threshold. Otherwise classify it as inconclusive. This interval expresses timestamp sensitivity, not a statistical confidence interval. Classify each run separately.

A submission supplies a standalone Python standard-library `analysis.py` taking the dataset directory as its only argument, printing one JSON object, and `result.json` with the reported numbers. Include `report.md` with the scope and interpretation. The fixed independent calculation in `check.py` checks the measurements and classifications. Numerical reproduction uses an absolute tolerance of 1e-9 in each reported unit. All three outcomes are admissible.
