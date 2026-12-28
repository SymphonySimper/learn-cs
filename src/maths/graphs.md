# Graphs and trees as mathematics

A **graph** is a set of things and a set of connections between them. That is all, and so nearly everything is a graph: roads, friendships, web links, network cables, package dependencies, the pointers in your program, the states of a game.

This has nothing to do with the graph of a function.

## Vocabulary

The things are **vertices** or **nodes**. The connections are **edges**. We write \\( G = (V, E) \\), and by habit use V and E for the counts as well.

```text
   A ----- B            A ----> B
   |     / |            ^       |
   |   /   |            |       v
   C ----- D            C <---- D
  undirected            directed
```

- **Undirected**: edges go both ways, like friendship. **Directed** (a **digraph**): edges have a direction, like following.
- **Weighted**: edges carry a number, such as a distance or a cost.
- **Degree**: how many edges a node has. In a directed graph, separate **in-degree** and **out-degree**.
- **Path**: a walk along edges. **Cycle**: a path that returns to its start.
- **Connected**: there is a path between any two nodes. A graph that is not connected falls into **connected components**.
- **Sparse**: few edges, about as many as nodes. **Dense**: close to the maximum, which is \\( \binom{n}{2} \\).

Real graphs are nearly always sparse. A social network may have a billion people, but each has some hundreds of friends.

**The handshake lemma:** the degrees add up to twice the number of edges, because each edge has two ends. So the number of nodes with an odd degree is always even.

## How to store one

- An **adjacency matrix** is a table with a 1 where there is an edge. Checking an edge takes one step, but the table has V² entries. For a million nodes that is a trillion.
- An **adjacency list** stores, for each node, a list of its neighbours. The space is V + E. This is the usual choice.

```c
#include <stdio.h>

int main(void) {
    /* Edges 0-1, 0-2, 1-2, 1-3, 2-3, stored compactly: the neighbours
       of node i are at positions start[i] to start[i+1]. */
    int start[] = {0, 2, 5, 8, 10};
    int neighbours[] = {1, 2, 0, 2, 3, 0, 1, 3, 1, 2};
    for (int v = 0; v < 4; v++) {
        printf("%d:", v);
        for (int i = start[v]; i < start[v + 1]; i++) printf(" %d", neighbours[i]);
        printf("\n");
    }
}
```

```output
0: 1 2
1: 0 2 3
2: 0 1 3
3: 1 2
```

This packed form of adjacency lists is called **compressed sparse row** (CSR). It is what serious graph and matrix libraries use.

The matrix view is not only for storage. If A is the adjacency matrix, the matrix product \\( A^k \\) counts the walks of length k between each pair of nodes. Google's first ranking algorithm, PageRank, was a computation on such a matrix.

## Trees

A **tree** is a connected graph without cycles. These statements all mean the same for a graph with n nodes:

- It is connected and has no cycle.
- It is connected and has n − 1 edges.
- There is exactly one path between any two nodes.

A tree is the cheapest way to connect everything. Remove any edge and it falls apart. Add any edge and you get a cycle.

A **rooted tree** has one node marked as the start, and then it gets family words: **parent**, **child**, **sibling**, **ancestor**, **descendant**. A node without children is a **leaf**. The **depth** of a node is its distance from the root, and the **height** is the greatest depth.

A tree where each node has b children has \\( b^h \\) leaves at height h. Turn it around: n leaves fit in a tree of height \\( \log_b n \\). This is the reason trees make things fast to find. With 500 children per node, as in a database index, four levels reach 62 billion items.

A **forest** is several trees. A **spanning tree** of a graph is a tree made of some of its edges that reaches all nodes.

## DAGs

A **directed acyclic graph** (DAG, pronounced like "dag") has directions and no cycles. DAGs describe anything where some things must come before others: build steps, spreadsheet cells, course prerequisites, Git history, neural network layers.

A graph can be put in a **topological order**, with all edges pointing forwards, exactly when it is a DAG. One direction is clear: with a cycle, nothing in it can come first. The other: a finite DAG always has a node without incoming edges, or you could walk backwards for ever. Put it first, remove it, and repeat.

## Special graphs

- **Bipartite**: the nodes split into two groups, and edges only go between the groups. Users and products, students and courses. A graph is bipartite exactly when it has no cycle of odd length.
- **Complete**, \\( K_n \\): all possible edges.
- **Planar**: it can be drawn without crossings. Maps are planar graphs, and four colours are enough to colour any of them.
- **Euler path**: uses each *edge* once. It exists in a connected graph when at most two nodes have an odd degree. This is easy to check.
- **Hamiltonian path**: visits each *node* once. No fast test for this is known. Two questions that sound alike can be worlds apart, and the theory part explains what that gap means.

**Graph colouring** gives neighbours different colours, with as few as possible. Compilers use it to assign variables to CPU registers: two variables that are alive at the same time are neighbours, and registers are the colours.

## Networks in the real world

Large real graphs share a few properties:

- **Small world.** Any two nodes are only a few steps apart, even among billions.
- **Power-law degrees.** Most nodes have few edges, and a few **hubs** have enormous numbers. An algorithm that is fine for a normal user times out for a celebrity. System design calls this the **hot key** or celebrity problem.
- **Clusters.** Your friends tend to know each other.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Node/vertex, edge | A thing, a connection |
| DAG | Directed graph without cycles |
| Topological sort | An order that respects all arrows |
| Connected component | An island of nodes that reach each other |
| Sparse, dense | Few edges, many edges |
| Spanning tree | The least set of edges that keeps all nodes connected |
| Fan-out | How many outgoing edges a node has. Loosely: how many calls one request causes |
| Bipartite | Two groups, with edges only across |

## Exercises

1. A network has 12 machines in a tree. How many cables? How many if every pair is wired directly?
2. Can seven people each have shaken hands with exactly three others?
3. `a` needs `b` and `c`, `b` needs `d`, `c` needs `d`. Give two valid build orders.
4. Git commits point to their parents. Why can that graph have no cycle?

<details><summary>Answers</summary>

1. 11, and 66.
2. No. The degrees would add to 21, but the sum must be even.
3. d, b, c, a and d, c, b, a.
4. The name of a commit is a hash of its content, which includes the names of its parents. A commit can only name commits that already exist. For a cycle you would have to know a hash before computing it.

</details>

## Going deeper

- *Introduction to Graph Theory*, Richard Trudeau. Short, friendly and cheap.
- *Networks*, Mark Newman, on graphs in the real world.
