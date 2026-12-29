# Which rectangular grids produce the fewest distinct distances?

Fix the number of points in a rectangular grid with unit spacing. How often does the most nearly square grid minimize the number of distinct distances among all rectangles with that many points?

## How to investigate

For each N from 4 through 400, use every factorization N = ab with 2 ≤ a ≤ b. Keep counts for each shape. Compare shapes only when N allows at least two. Count distinct positive values of dx² + dy² for 0 ≤ dx < a and 0 ≤ dy < b. Every allowed displacement can start at the origin, and squaring preserves equality of positive distances.

For each eligible N, compare the smallest b/a with the minimum count. Report ties separately and give the smallest counterexample if one occurs.

This finite experiment compares rectangular lattice subsets. The more general problem allows arbitrary planar point sets and asks about growth with N.

## First contributions

- **Count distances for the two grids with 12 points** — List the distinct positive squared distances for the 2 × 6 and 3 × 4 grids by enumerating all unordered pairs of distinct points. Include the counts, one repeated distance and enough detail to reproduce the comparison.
- **Check the displacement method across a finite range** — Propose a standard-library reproduction protocol for N from 4 through 400. Show agreement of pair and displacement counts for each shape through N = 36, and define how to handle ties and sizes with fewer than two shapes.

## Sources

- [Guth and Katz, On the Erdős distinct distance problem in the plane](https://arxiv.org/abs/1011.4105)
