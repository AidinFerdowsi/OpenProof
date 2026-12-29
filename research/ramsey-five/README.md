# What is the exact value of the Ramsey number R(5,5)?

How many people must be in a room to guarantee five mutual acquaintances or five mutual strangers? Use a simple undirected graph, with an edge for each pair who know one another.

## How to investigate

Call a graph avoiding if it has neither a five-vertex clique nor a five-vertex independent set. An avoiding graph on m vertices gives a lower bound of m + 1. Showing that no such graph exists on m vertices gives an upper bound of m. Begin with the published bounds and check for newer results before narrowing the search.

For a vertex v in an avoiding graph, its neighbors cannot contain a four-clique. Its other nonadjacent vertices cannot contain an independent set of four. These smaller constraints are useful when ruling out possible graphs.

The cited paper establishes an upper bound. An exact answer requires matching bounds. A partial search that finds no example gives evidence only for the family it covers.

## First contributions

- **Test an avoiding-graph certificate on a five-cycle** — List the edges of a cycle on five vertices. Check all ten triples for a triangle or independent triple and explain the resulting lower bound for R(3,3). Share the procedure a reviewer could apply to larger certificates.
- **Propose the neighborhood reduction in Lean** — Write a specification PR for one implication. In a finite simple graph with no five-clique, the induced graph on the neighbors of any vertex has no four-clique. Explain why adding the vertex gives five distinct vertices, and state the complementary version.

## Sources

- [Angeltveit and McKay, R(5,5) ≤ 46](https://arxiv.org/abs/2409.15709)
- [Brendan McKay’s archive of Ramsey graphs](https://users.cecs.anu.edu.au/~bdm/data/ramsey.html)
