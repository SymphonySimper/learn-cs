# Flows, matching and linear programming

Some problems look different on the surface and turn out to be the same machine inside. Maximum flow is the best example. If you can recognise it, you can solve scheduling, assignment and image processing problems with one algorithm.

## Maximum flow

A network of pipes, each with a capacity, from a **source** s to a **sink** t. How much can flow per second? Two rules: no pipe carries more than its capacity, and at every node except s and t, as much goes out as comes in.

**The idea (Ford–Fulkerson):** find any path from s to t with room left, and push as much as fits. Repeat.

Being greedy could go wrong, since an early path may block a better one. The trick: whenever you push f along an edge, add f to a **reverse edge**. A later path may use it, and that means "send some of it back". So mistakes can be undone. The graph with remaining capacities is the **residual graph**. If it has no path left, the flow is maximal.

```c
#include <stdio.h>
#include <string.h>

enum { N = 6 };
static int cap[N][N];

int max_flow(int s, int t) {
    int total = 0;
    for (;;) {
        int from[N], queue[N], head = 0, tail = 0;      /* BFS: Edmonds-Karp */
        memset(from, -1, sizeof from);
        queue[tail++] = s;
        from[s] = s;
        while (head < tail && from[t] < 0) {
            int u = queue[head++];
            for (int v = 0; v < N; v++)
                if (from[v] < 0 && cap[u][v] > 0) { from[v] = u; queue[tail++] = v; }
        }
        if (from[t] < 0) return total;
        int f = 1 << 30;
        for (int v = t; v != s; v = from[v])
            if (cap[from[v]][v] < f) f = cap[from[v]][v];
        for (int v = t; v != s; v = from[v]) {
            cap[from[v]][v] -= f;
            cap[v][from[v]] += f;                       /* may be undone later */
        }
        total += f;
    }
}

int main(void) {
    cap[0][1] = 16; cap[0][2] = 13; cap[1][3] = 12; cap[2][1] = 4;
    cap[3][2] = 9;  cap[2][4] = 14; cap[4][3] = 7;  cap[3][5] = 20; cap[4][5] = 4;
    printf("max flow %d\n", max_flow(0, 5));
}
```

```output
max flow 23
```

With BFS it takes O(V · E²) at most. **Dinic's algorithm** is faster in practice.

## Max flow = min cut

A **cut** divides the nodes in two sets, with s on one side and t on the other. Its capacity is the sum of the edges that lead across. All flow must pass through every cut, so no flow can be larger than any cut.

The theorem says that the largest flow *equals* the smallest cut. So the algorithm also finds the **bottleneck**: the nodes still reachable from s in the final residual graph are one side.

This is an example of **duality**: a maximisation and a minimisation problem that meet at the same value. Each solution of one is a proof for the other. If someone doubts that 23 is the maximum, show them the cut.

## Problems in disguise

**Matching.** Applicants and jobs, with edges where someone is qualified. You want to fill as many jobs as possible, with one job per person. Add a source to all applicants and a sink from all jobs, with all capacities 1. The maximum flow is the largest **bipartite matching**.

**Assignment with costs.** Each pair has a cost: drivers and passengers. The **Hungarian algorithm** finds the cheapest complete assignment in O(n³). Min-cost flow is the general case.

**Disjoint paths.** How many cables must fail before two cities are cut off? Capacities 1, and the min cut is the answer (**Menger's theorem**).

**Image segmentation.** Pixels are nodes, neighbours are connected strongly if they look alike, the source is "foreground" and the sink "background". The min cut is the best outline.

**Project selection.** Projects bring profit but need equipment that costs money. A min cut chooses the best set.

## Stable matching

Students and hospitals rank each other. A matching is **stable** if no student and hospital would both rather have each other. **Gale–Shapley**: every free student applies to their favourite that has not refused yet. Each hospital keeps the best offer so far and refuses the others. It always ends, and always stably. It is best for the side that *proposes*. Real systems place doctors and pupils this way, and it was honoured with a Nobel Prize in economics in 2012.

## Linear programming again

Maximum flow is a **linear program**: maximise a linear function under linear constraints. So are shortest paths. LP is the general theory above them, with duality for everything. Some practical advice:

1. Can you write your problem as linear constraints on numbers? Use a solver (HiGHS, Gurobi, OR-Tools). It will beat what you write yourself.
2. Do variables have to be whole numbers? Then it is integer programming: harder, but solvers are astonishingly good.
3. For purely logical constraints, use a **SAT**, **SMT** or **constraint programming** solver.

Special structure helps: in flow and matching problems with whole capacities, the LP solution is automatically whole.

## Reductions

What we did in this chapter is to **reduce** one problem to another: translate the input, run a known algorithm, and translate the answer back. It is the most powerful way of thinking in algorithms. In the next chapter, we use it in the other direction, to show that problems are *hard*.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Source, sink | Where flow begins and ends |
| Residual graph | What can still be changed |
| Augmenting path | A path that increases the flow |
| Min cut | The cheapest way to separate two nodes; the bottleneck |
| Bipartite matching | Pairing between two groups |
| Duality | A paired problem whose best value is the same |
| LP relaxation | Forgetting that variables must be whole |
| Reduction | Solving a problem by translating it into another |

## Exercises

1. Teachers can each supervise at most 3 exams, and each is available only for some. Can all exams be covered? Draw the network.
2. In the example, find the min cut and check that it has capacity 23.
3. Your network must survive the failure of any single router. How do you test this with flows?

<details><summary>Answers</summary>

1. Source → teacher (3), teacher → exam where available (1), exam → sink (1). All are covered if the flow equals the number of exams.
2. Separate {0, 1, 2, 4} from {3, 5}: edges 1→3 (12), 4→3 (7), 4→5 (4). The sum is 23.
3. Split each router into "in" and "out" with an edge of capacity 1 between them. For each pair of end points, the flow must be at least 2.

</details>

## Going deeper

- *Algorithm Design*, Kleinberg and Tardos, chapter 7. Excellent on disguises.
- Google OR-Tools, a free library with tutorials.
