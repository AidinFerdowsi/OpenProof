# Which short run patterns cost Powersort the most extra work?

Given a sequence of sorted runs with 12 elements in total, which run lengths produce the largest gap between Powersort’s merge cost and the best possible cost for that same run order?

## How to investigate

Treat each ordered composition of 12 into positive integers as an abstract list of run lengths. Charge a merge the sum of its two input lengths. The optimum preserves the left-to-right order of the runs. For each contiguous interval of runs, minimize the costs of its two subintervals over all splits and add the interval’s total length. A single run costs zero.

Evaluate binary Powersort from the paper on exactly the same lists. Record the maximum absolute excess in merge cost, every tie and at least one explicit merge tree for each method on a maximizing case.

The inputs are supplied run lengths. The experiment omits run discovery, short-run extension, implementation overhead and wall-clock timing. Its result concerns a finite input size.

## First contributions

- **Compute optimal merge costs for runs totaling twelve** — Share a dynamic program and the number of ordered compositions examined. Compare it with exhaustive adjacent merges on every composition of 6. Include a single-run example and a case where the split changes the cost.
- **Trace Powersort on two short run patterns** — Follow the paper’s binary merge policy on run lengths [2, 3, 7] and [4, 2, 2, 4]. Record the boundary powers, merge order and total cost for each. Include enough arithmetic to check exact midpoint decisions.

## Sources

- [Munro and Wild, Nearly-Optimal Mergesorts](https://arxiv.org/abs/1805.04154)
- [Published ESA paper and algorithm description](https://doi.org/10.4230/LIPIcs.ESA.2018.63)
