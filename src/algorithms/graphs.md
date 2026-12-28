# Graph algorithms

If BFS and DFS are new to you, begin with [step by step](search-by-hand.md).

You know from the maths part what graphs are. Now we compute with them. Learn two searches well and most of the rest is a variation.

## One search, different to-do lists

Every graph search follows this pattern:

```text
put the start in the to-do list and mark it as seen
while the to-do list is not empty:
    take out a node
    for each neighbour not yet seen: mark it, put it in the list
```

| The list is a | You get | Finds |
|---|---|---|
| queue | **breadth-first search** (BFS) | shortest paths by number of steps |
| stack (or recursion) | **depth-first search** (DFS) | structure: cycles, components, order |
| priority queue by distance | **Dijkstra** | shortest paths with weights |
| priority queue by distance + estimate | **A\*** | the same, faster, to one goal |

Without the mark "seen", you would go in circles for ever. BFS and DFS cost O(V + E).

## BFS on a grid

A map in a game is a graph without being stored as one: each free cell is a node, connected to its four neighbours.

```c
#include <stdio.h>
#include <string.h>

enum { H = 6, W = 12 };
static char map[H][W + 1] = {
    "S..#........",
    ".#.#.####...",
    ".#...#..#.#.",
    ".#####..#.#.",
    "......#...#.",
    ".####...#.#G",
};

int main(void) {
    int dist[H][W], from[H][W], queue[H * W], head = 0, tail = 0;
    memset(dist, -1, sizeof dist);
    dist[0][0] = 0;
    queue[tail++] = 0;
    int goal = -1;
    while (head < tail) {
        int c = queue[head++], y = c / W, x = c % W;
        if (map[y][x] == 'G') { goal = c; break; }
        int dy[] = {-1, 1, 0, 0}, dx[] = {0, 0, -1, 1};
        for (int d = 0; d < 4; d++) {
            int ny = y + dy[d], nx = x + dx[d];
            if (ny < 0 || nx < 0 || ny >= H || nx >= W) continue;
            if (map[ny][nx] == '#' || dist[ny][nx] >= 0) continue;
            dist[ny][nx] = dist[y][x] + 1;
            from[ny][nx] = c;                   /* remember how we got here */
            queue[tail++] = ny * W + nx;
        }
    }
    if (goal < 0) return 1;
    printf("%d steps\n", dist[goal / W][goal % W]);
    for (int c = from[goal / W][goal % W]; c != 0; c = from[c / W][c % W])
        map[c / W][c % W] = '*';
    for (int y = 0; y < H; y++) printf("%s\n", map[y]);
}
```

```output
20 steps
S**#******..
.#*#*####***
.#***#..#.#*
.#####..#.#*
......#...#*
.####...#.#G
```

BFS works in rings: all nodes at distance 1, then 2, and so on. So the first time it reaches a node is by a shortest path. The `from` links lead you back.

## What DFS reveals

**Cycles.** In a directed graph, colour nodes: white (unseen), grey (on the present path), black (finished). An edge to a *grey* node closes a cycle. Used to detect import cycles and deadlocks.

**Topological order.** Write down each node when it is finished, and reverse the list. Everything comes after its prerequisites. The other way is **Kahn's algorithm**: repeatedly take a node without incoming edges. If none is left but nodes remain, there is a cycle. It also shows what can be done in parallel.

**Components.** Start a search from each unseen node. Each start is a new component. "Flood fill" in a paint program is this.

**Strongly connected components** in directed graphs: groups in which everybody reaches everybody. Tarjan's algorithm finds them in one DFS. After merging each group into one node, the rest is always a DAG.

## Dijkstra: weighted shortest paths

Always continue from the unfinished node with the smallest known distance. That distance is final, because any other route would have to pass through nodes that are farther away already. This argument fails if weights can be negative.

```c
#include <limits.h>
#include <stdio.h>

enum { N = 6 };
int main(void) {
    const char *name[N] = {"A", "B", "C", "D", "E", "F"};
    int w[N][N] = {                       /* 0: no road */
        {0, 7, 9, 0, 0, 14}, {7, 0, 10, 15, 0, 0}, {9, 10, 0, 11, 0, 2},
        {0, 15, 11, 0, 6, 0}, {0, 0, 0, 6, 0, 9}, {14, 0, 2, 0, 9, 0}};
    int dist[N], prev[N], done[N] = {0};
    for (int i = 0; i < N; i++) { dist[i] = INT_MAX; prev[i] = -1; }
    dist[0] = 0;
    for (int round = 0; round < N; round++) {
        int u = -1;
        for (int i = 0; i < N; i++)       /* a heap would do this in log n */
            if (!done[i] && (u < 0 || dist[i] < dist[u])) u = i;
        if (dist[u] == INT_MAX) break;
        done[u] = 1;
        for (int v = 0; v < N; v++)
            if (w[u][v] && dist[u] + w[u][v] < dist[v]) {
                dist[v] = dist[u] + w[u][v];    /* "relaxing" the edge */
                prev[v] = u;
            }
    }
    printf("A to E: %d, backwards:", dist[4]);
    for (int v = 4; v >= 0; v = prev[v]) printf(" %s", name[v]);
    printf("\n");
}
```

```output
A to E: 20, backwards: E F C A
```

With a heap, it takes O((V + E) log V).

**A\*** adds an estimate h of the remaining distance and takes the node with the smallest distance + h. If h never overestimates (it is **admissible**), the result is still optimal. On a map, the straight line is such an estimate. It pulls the search towards the goal, and game characters find their way with it.

**Bellman–Ford** allows negative weights: relax all edges V − 1 times. If something still improves after that, there is a negative cycle. This takes O(V · E). Internet routing between neighbours (distance vector) is a distributed version of it.

**Floyd–Warshall** gives the shortest paths between *all* pairs with three nested loops, in O(V³).

Real route planners precompute shortcuts (**contraction hierarchies**) and answer continental queries in under a millisecond.

## Minimum spanning tree

The task is to connect everything with the least total cable. Both algorithms are greedy:

- **Kruskal**: sort the edges, and take each one unless it closes a cycle. A **union–find** structure ([a later chapter](advanced-structures.md)) checks that almost for free.
- **Prim**: grow a tree, always adding the cheapest edge that leads out.

If you leave out the most expensive edges, you get clusters.

## Importance

**PageRank**: a node is important if important nodes link to it. **Betweenness**: how many shortest paths pass through. **Degree**: how many neighbours. Which one is right depends on the question.

## Choosing

| Question | Algorithm |
|---|---|
| Fewest steps | BFS |
| Cheapest path | Dijkstra, or A\* with one goal |
| Negative weights | Bellman–Ford |
| All pairs, small graph | Floyd–Warshall |
| In which order? | topological sort |
| Can I reach it? What belongs together? | DFS or BFS |
| Cheapest network | Kruskal, Prim |
| How much fits through? | maximum flow (later chapter) |

The real skill is to *see* the graph. States of a puzzle are nodes, and moves are edges. Currencies are nodes, and exchange rates are edges. Words are nodes, joined if they differ in one letter.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Traversal | Visiting all nodes |
| Frontier | Seen but not yet processed nodes |
| Relaxation | Improving a distance through an edge |
| Admissible heuristic | An estimate that never overestimates |
| SCC | Strongly connected component |
| MST | Minimum spanning tree |
| Implicit graph | One whose edges are computed when needed |

## Exercises

1. You have jugs of 3 and 5 litres and need exactly 4. Model it as a graph. Which search do you use?
2. Why does DFS not find shortest paths?
3. A build has 500 targets. How do you find how fast it could be with unlimited cores?
4. Rewrite the Dijkstra example with the heap from [the heaps chapter](heaps.md).

<details><summary>Answers</summary>

1. Nodes are pairs (a, b) of contents, edges are filling, emptying and pouring. BFS gives the fewest moves: 6.
2. It follows the first path it finds as deep as it goes, which may be a long detour.
3. The longest path through the DAG, weighted by duration (the critical path). In topological order: finish(v) = time(v) + the largest finish among its prerequisites.

</details>

## Going deeper

- Red Blob Games (redblobgames.com), Amit Patel's interactive pages on A\* and grids. The best there is.
- *Algorithms*, Jeff Erickson, chapters 5 to 9.
- *Algorithm Design*, Kleinberg and Tardos.
