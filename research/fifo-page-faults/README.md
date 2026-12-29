# How short can a FIFO page trace be before extra memory hurts?

With a first-in, first-out page replacement policy, increasing capacity can increase the number of misses. Find the shortest examples among traces of up to 12 requests using at most five different pages.

## How to investigate

Start both queues empty, with room for three and four pages respectively. On a hit preserve the insertion order. On a miss count one fault, evict the oldest resident if necessary and append the requested page. Compare total faults on the same trace.

Enumerate traces in increasing order of length. Rename pages by the order of first appearance to remove duplicate relabelings. At the first length with strictly more faults for the larger capacity, count all witness patterns up to renaming and publish one pair of full traces.

A minimality claim needs exhaustive coverage of every shorter length under these exact conditions. Report the tested bound when a search stops early.

## First contributions

- **Trace two FIFO queues side by side** — Hand-simulate the requests 1 2 3 4 1 2 5 1 2 3 4 5 with capacities three and four. Show the ordered contents and cumulative faults after every request. Identify a hit that preserves queue order.
- **Validate enumeration up to page renaming** — Propose an enumeration protocol in which each new page gets the next unused integer. Compare its canonical traces with direct enumeration and relabeling for lengths one through six over five page names. State the resulting counts and coverage argument.

## Sources

- [Bélády, Nelson and Shedler, An anomaly in space-time characteristics of certain programs running in a paging machine](https://research.ibm.com/publications/an-anomaly-in-space-time-characteristics-of-certain-programs-running-in-a-paging-machine)
