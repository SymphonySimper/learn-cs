# Hard problems and how to live with them

Your boss asks for a program that finds the best delivery route. You search for weeks and find nothing faster than trying everything. Are you not clever enough? Probably nobody is. For thousands of practical problems, no efficient algorithm is known, and they are all the same problem in disguise.

The theory comes in the next part. Here you learn to *recognise* such problems, and what to do then.

## The short version of NP-completeness

- **P**: problems that can be *solved* in polynomial time.
- **NP**: problems where a proposed solution can be *checked* in polynomial time.
- **NP-hard**: at least as hard as everything in NP. If you could solve one of them fast, you could solve all of NP fast.
- **NP-complete**: in NP and NP-hard.

Whether P = NP is the most famous open question in computer science. Nearly everyone believes that they differ, and so that no fast algorithm for NP-complete problems exists.

## The usual suspects

| Problem | Question |
|---|---|
| SAT | Can this logical formula be made true? |
| Travelling salesman | A round trip through all cities below length k? |
| Knapsack, subset sum | A selection with exactly this sum? |
| Bin packing | Do all items fit in k boxes? |
| Graph colouring | Are k colours enough? |
| Clique | k people who all know each other? |
| Vertex cover, set cover | k nodes that touch all edges? |
| Hamiltonian path | A path that visits every node once? |
| Job scheduling | With dependencies and several machines, done by time t? |
| Integer programming | Whole numbers that satisfy these inequalities? |
| Dependency resolution | Package versions that all fit together? |

Small changes decide everything:

| Easy | Hard |
|---|---|
| Shortest path | Longest simple path |
| Two colours | Three colours |
| Each *edge* once (Euler) | Each *node* once (Hamilton) |
| Matching pairs | Matching triples |
| 2-SAT | 3-SAT |
| Linear programming | Integer programming |

**Warning signs:** "the best subset", "the best order", "the best grouping", with choices that influence each other globally.

## What to do

"NP-hard" does not mean hopeless. It means that no algorithm is fast, exact, *and* works for every input. Give up one of the three.

**1. Is your n small?** Up to 20 or 25, brute force with bitmask DP is fine.

**2. Is your case special?** Colouring is easy for intervals, and many problems are easy on trees. Knapsack is easy with small numbers. If some parameter k is small, an algorithm in O(2ᵏ · n) may do: this is called **fixed-parameter tractable**.

**3. Use a solver.** SAT, SMT and integer programming solvers handle real cases with hundreds of thousands of variables. Real problems have structure that worst cases do not. Translating your problem for a solver is often a day's work, and hard to beat.

**4. Approximate, with a guarantee.** Vertex cover: take both ends of any uncovered edge, and repeat. That is at most twice the optimum, since any solution needs at least one of the two. For metric travelling salesman, 1.5 times the optimum is possible.

**5. Heuristics, without a guarantee.** Start with something and improve it by local changes:

```c
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

enum { N = 200 };
static double x[N], y[N];
static int tour[N];

double d(int a, int b) { return hypot(x[a] - x[b], y[a] - y[b]); }
double length(void) {
    double s = 0;
    for (int i = 0; i < N; i++) s += d(tour[i], tour[(i + 1) % N]);
    return s;
}

int main(void) {
    unsigned seed = 7;
    for (int i = 0; i < N; i++) {
        seed = seed * 1103515245u + 12345u; x[i] = seed >> 16 & 1023;
        seed = seed * 1103515245u + 12345u; y[i] = seed >> 16 & 1023;
        tour[i] = i;
    }
    printf("random order:      %6.0f\n", length());

    for (int i = 1; i < N; i++) {                    /* go to the nearest */
        int best = i;
        for (int j = i; j < N; j++)
            if (d(tour[i - 1], tour[j]) < d(tour[i - 1], tour[best])) best = j;
        int t = tour[i]; tour[i] = tour[best]; tour[best] = t;
    }
    printf("nearest neighbour: %6.0f\n", length());

    for (int improved = 1; improved;) {              /* 2-opt: undo crossings */
        improved = 0;
        for (int i = 0; i < N - 1; i++)
            for (int j = i + 2; j < N; j++) {
                int a = tour[i], b = tour[i + 1], c = tour[j], e = tour[(j + 1) % N];
                if (e == a || d(a, c) + d(b, e) >= d(a, b) + d(c, e) - 1e-9) continue;
                for (int l = i + 1, r = j; l < r; l++, r--) {
                    int t = tour[l]; tour[l] = tour[r]; tour[r] = t;
                }
                improved = 1;
            }
    }
    printf("after 2-opt:       %6.0f\n", length());
}
```

```output
random order:      104982
nearest neighbour:  14700
after 2-opt:        12098
```

Trying all orders of 200 cities is out of the question. This takes milliseconds and typically ends within about 5% of the best. Good solvers have found *proven* optimal tours through 85,900 points.

**6. Change the question.** Does the user need the best route, or one that is better than today's? Often you can relax a rule and get an easy problem.

## Bounds tell you when to stop

Even if you do not know the optimum, you can bound it. The minimum spanning tree is never longer than the best tour. If your tour is 4% above some lower bound, searching for another week can gain 4% at most. Solvers report this as the **optimality gap**.

## Hardness as a tool

Cryptography *needs* hard problems. But it needs them to be hard for *random* cases, not only in the worst case, and NP-completeness does not promise that. Factoring is not even believed to be NP-complete.

## Jargon you can now read

| Term | Meaning |
|---|---|
| P, NP | Solvable fast; checkable fast (NP is *not* "not polynomial") |
| NP-hard, NP-complete | As hard as anything in NP; and itself in NP |
| Intractable | No efficient algorithm (known) |
| Heuristic, metaheuristic | Rule of thumb; a general scheme such as annealing |
| Local search, 2-opt | Improving by small changes |
| SAT solver | A program that finds satisfying assignments |
| Optimality gap | How far from the best you may still be |
| FPT | Fixed-parameter tractable |

## Exercises

1. Which are hard? (a) Assign 100 employees to 100 tasks at the lowest cost. (b) Divide 100 tasks among 3 people so that all finish as early as possible. (c) Find the cheapest network joining 100 villages. (d) Find the cheapest network joining 20 chosen ones of the villages, using others if useful.
2. A Sudoku solver: why is Sudoku in NP? Would you write an algorithm or use SAT?
3. Show that if you can quickly *decide* "is there a tour of length ≤ k?", you can also find the length of the best tour quickly.

<details><summary>Answers</summary>

1. (a) Easy: Hungarian algorithm. (b) Hard: like bin packing. (c) Easy: spanning tree. (d) Hard: the Steiner tree.
2. A filled grid is checked quickly. (The question concerns grids of size n² × n². The ordinary 9 × 9 is a constant.) Backtracking is enough for 9 × 9, and SAT solves it in milliseconds, too.
3. Binary search over k.

</details>

## Going deeper

- *Computers and Intractability*, Garey and Johnson. Still the catalogue to look things up in.
- *In Pursuit of the Traveling Salesman*, William Cook.
- "SAT/SMT by Example", Dennis Yurichev. Free.
