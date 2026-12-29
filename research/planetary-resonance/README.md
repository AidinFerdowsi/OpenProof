# How sensitive are near-2:1 planet counts to the chosen tolerance?

Some neighboring planets complete close to two inner orbits for each outer orbit. How many observed pairs enter the sample when the allowed relative deviation from 2:1 widens from 1% to 2%?

## How to investigate

Freeze a dated extract of the archive’s `ps` table with `default_flag = 1`. Preserve planet name, host name, period in days and period-limit flag. Use systems with at least two planets and complete, positive, unambiguous periods. Flag exclusions by reason. Sort periods within hosts, and pair each entry only with the next one.

For each ratio r = outer period / inner period, compute |r/2 − 1|. Use inclusive 1% and 2% thresholds. Report eligible pairs, pairs in each window, and the list entering the wider window. Report unique host counts as a separate statistic.

The sample covers known planets. An undetected planet can change which pairs appear adjacent. Period ratios alone cannot establish dynamical resonance.

## First contributions

- **Define a reproducible sample of planet periods** — Share the exact archive query, retrieval date, field units and a small example from one multi-planet host. Explain how to avoid duplicate parameter sets and how to handle missing or censored periods.
- **Check adjacent-pair and tolerance logic** — Propose a standard-library analysis protocol and test its counting logic on synthetic hosts. Include an unsorted three-planet system, exact ratios 1.96 and 2.02, and an excluded system with a missing period. State the expected pair counts.

## Sources

- [NASA Exoplanet Archive, Planetary Systems column definitions](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)
- [NASA Exoplanet Archive, querying tables with TAP](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html)
