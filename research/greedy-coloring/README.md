# How much can a tie change greedy graph coloring?

Visit high-degree vertices first and give each the smallest available color. Across all simple graphs on six labeled vertices, how far apart can the best and worst results be when only tied degrees may change order?

## How to investigate

Enumerate subsets of the 15 possible undirected edges on vertices 0 through 5. Group vertices by their original degree and process groups in descending order. Try every permutation within each group. At a vertex choose the least nonnegative integer absent from its previously colored neighbors.

For each graph record the minimum and maximum number of colors over these orders. Report the largest difference, the number of labeled graphs attaining it and an edge list with two witnessing orders. Verify that every edge joins differently colored vertices.

The minimum here is taken over degree-respecting greedy orders. Determining the graph’s chromatic number would require a separate argument. Counts include distinct labelings of isomorphic graphs.

## First contributions

- **Find two colorings of the six-cycle** — On the cycle 0–1–2–3–4–5–0 try two vertex orders that use different numbers of greedy colors. Record each order and its color assignments, then check all edges. Explain why the orders respect decreasing degree.
- **Verify the tied-order generator** — Propose a finite search protocol and compare within-degree permutations with filtering all vertex orders on each four-vertex graph. Record the graph counts, valid order counts and any disagreement in the best or worst color totals.

## Sources

- [Welsh and Powell, An upper bound for the chromatic number of a graph and its application to timetabling problems](https://academic.oup.com/comjnl/article-abstract/10/1/85/376064)
- [NetworkX, largest-first ordering and greedy coloring source](https://networkx.org/documentation/stable/_modules/networkx/algorithms/coloring/greedy_coloring.html)
