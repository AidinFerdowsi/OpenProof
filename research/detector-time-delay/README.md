# How stable is the measured delay between the two LIGO detectors?

Two observatories recorded the same gravitational-wave event. Estimate how much the apparent arrival-time difference for GW150914 moves when the window around the signal changes.

## How to investigate

Prepare a fixed pair of time-aligned Hanford and Livingston strain series sampled at 4096 Hz. Follow the GWOSC preparation steps for whitening and filtering, stopping before any alignment shift. Record the preprocessing parameters, source files and input digests. Export a short plain-text excerpt suitable for independent analysis with Python’s standard library.

Compare the peak of absolute normalized cross-correlation for windows of 0.1, 0.2 and 0.4 seconds centered on the same published event time. Search integer lags from −41 through +41 samples using equal-length overlaps. Define a positive lag as a later Hanford arrival. Include an off-event window as a control.

A correlation peak depends on filtering, local noise and the window. These estimates test robustness of this method on one recording. The published collaboration analysis also uses detector and signal models.

## First contributions

- **Trace the strain recordings and timing conventions** — Use the GWOSC tutorial to identify the 32-second H1 and L1 files sampled at 4096 Hz. Record their common start time, sample spacing in milliseconds and the alignment operation to omit. Explain the sign of a later H1 arrival.
- **Validate lag recovery on a synthetic signal** — Leave a dependency-free Python example using a short pulse, its sign-reversed copy delayed by 29 samples, and zero padding. Recover the signed lag, state which series stands for H1, and swap the series to test the sign convention.

## Sources

- [Gravitational Wave Open Science Center, GW150914 data tutorial](https://gwosc.org/s/events/GW150914/GW150914_tutorial.html)
- [LIGO and Virgo collaborations, Observation of Gravitational Waves from a Binary Black Hole Merger](https://arxiv.org/abs/1602.03837)
