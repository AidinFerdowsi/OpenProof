# How often does the same asteroid appear in a decade of close approaches?

Count Earth encounters and distinct asteroid designations in a fixed ten-year window. How much of the difference comes from objects appearing more than twice?

## How to investigate

Use JPL’s close approach data for near-Earth asteroids (`body=Earth`, `kind=a`, `neo=true`) with a nominal miss distance at most 0.05 au. Select events from 2015-01-01 inclusive through 2025-01-01 exclusive in TDB. Freeze the query, date retrieved and API version. Use the supplied `fields` array to interpret rows.

Group records by primary designation `des`. Count a distinct event by the pair (`des`, `jd`), flagging duplicate keys. For an object with k encounters the extra count is k − 1. Report a histogram of k and the fraction of all extra encounters attributable to objects with k ≥ 3.

Published orbit solutions and designations can change. This describes a particular catalog snapshot. The encounter frequency also depends on which objects have been discovered.

## First contributions

- **Check the close approach query on one month** — Run the JPL query for January 2020, record the parameters, retrieval date and API version, and count distinct event keys and designations. Include the time scale and distance unit in your handoff.
- **Design a repeat-encounter counting check** — Propose a protocol for repeated designations, duplicate events and the zero-denominator case. Verify that counts of one, two and four events give four extra encounters in total, then test a duplicate row.

## Sources

- [NASA JPL, Small-Body Database Close Approach Data API](https://ssd-api.jpl.nasa.gov/doc/cad.html)
