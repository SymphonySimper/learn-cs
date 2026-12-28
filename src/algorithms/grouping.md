# Grouping similar things

Customers who buy alike, photos of the same person, points close together on a map. "Which things belong together?" sounds like one question, but it's several, and their names are easily confused:

| You have | You want | Name |
|---|---|---|
| things without labels, and a number k | k groups of similar things | **k-means** (clustering) |
| labelled examples and one new thing | its label | **k-nearest neighbours** (k-NN) |
| pairs "these two belong together" | the resulting groups | **union–find** |
| distances, but no k | groups that lie close | cutting a spanning tree, DBSCAN |

The *k* means something different in each. In k-means it's the number of *groups*, and in k-NN the number of *neighbours* you ask.

## What does "similar" mean?

You need a number for "how far apart". For points, the usual **distance** (Pythagoras):

\\[ d = \sqrt{(x_1 - x_2)^2 + (y_1 - y_2)^2} \\]

Everything that can be written as numbers is a point: a customer = (age, orders per year). But watch the units! If one is 0–100 and the other 0–100,000, only the second counts. So first bring all to the same scale.

To *compare* distances you don't need the root. If a² < b², then also a < b.

## k-means

Six people, their ages: `18 20 22 60 63 66`. Two groups, k = 2. You see them. How does a program find them?

Put down two **centres** somewhere, say at 18 and 20. Then two steps, again and again:

1. **Assign**: each point goes to the nearer centre.
2. **Move**: each centre goes to the average of its points.

```text
centres 18, 20       18 | 20 22 60 63 66         averages: 18 and 46.2
centres 18, 46.2     18 20 22 | 60 63 66         averages: 20 and 63
centres 20, 63       18 20 22 | 60 63 66         nothing changes: done
```

A bad start, and still right after two rounds. The same with points in a plane:

```c
#include <stdio.h>

enum { N = 9, K = 3 };

int main(void) {
    double p[N][2] = {{1, 1}, {2, 1}, {1, 2}, {8, 1}, {9, 2}, {8, 2}, {4, 8}, {5, 9}, {5, 8}};
    double c[K][2] = {{1, 1}, {2, 1}, {8, 1}};            /* a poor start: two in the same group */
    int group[N] = {0};
    for (int round = 1, changed = 1; changed; round++) {
        changed = 0;
        for (int i = 0; i < N; i++) {                      /* 1. assign to the nearest centre */
            int nearest = 0; double best = 1e9;
            for (int k = 0; k < K; k++) {
                double dx = p[i][0] - c[k][0], dy = p[i][1] - c[k][1], d = dx * dx + dy * dy;
                if (d < best) { best = d; nearest = k; }
            }
            if (group[i] != nearest) { group[i] = nearest; changed = 1; }
        }
        for (int k = 0; k < K; k++) {                      /* 2. move to the average */
            double sx = 0, sy = 0; int n = 0;
            for (int i = 0; i < N; i++) if (group[i] == k) { sx += p[i][0]; sy += p[i][1]; n++; }
            if (n) { c[k][0] = sx / n; c[k][1] = sy / n; }
        }
        printf("round %d:", round);
        for (int k = 0; k < K; k++) printf("  (%.1f, %.1f)", c[k][0], c[k][1]);
        printf("\n");
    }
    char map[10][11]; for (int y = 0; y < 10; y++) for (int x = 0; x < 11; x++) map[y][x] = x == 10 ? 0 : '.';
    for (int i = 0; i < N; i++) map[(int)p[i][1]][(int)p[i][0]] = 'a' + group[i];
    for (int y = 9; y >= 0; y--) printf("%s\n", map[y]);
}
```

```output
round 1:  (1.0, 1.5)  (4.0, 6.5)  (8.3, 1.7)
round 2:  (1.3, 1.3)  (4.7, 8.3)  (8.3, 1.7)
round 3:  (1.3, 1.3)  (4.7, 8.3)  (8.3, 1.7)
.....b....
....bb....
..........
..........
..........
..........
..........
.a......cc
.aa.....c.
..........
```

**Where it breaks**:

- *You* must say k. Try several, and take the one after which it hardly improves (the **elbow**).
- A bad start can lead to a bad end. So several attempts with random starts.
- It only finds roundish groups of similar size. For a ring around a dot, it fails.

More on this, including better starting points, comes in [unsupervised learning](../ml/unsupervised.md).

## k-nearest neighbours

Now the points have *names*: apple or orange. A new fruit lies between them. What is it? Ask the k nearest, and let them vote.

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct { double weight, colour; const char *name; double d; } Fruit;   /* colour: 0 green, 10 orange */
int nearer(const void *a, const void *b) {
    double x = ((const Fruit *)a)->d, y = ((const Fruit *)b)->d;
    return (x > y) - (x < y);
}

const char *guess(double weight, double colour, int k) {
    Fruit f[] = {{15, 2, "apple", 0}, {17, 3, "apple", 0}, {14, 1, "apple", 0}, {16, 9, "orange", 0},
                 {18, 8, "orange", 0}, {15, 9, "orange", 0}, {17, 7, "orange", 0}};       /* weight in 10 g */
    int n = sizeof f / sizeof *f, apples = 0;
    for (int i = 0; i < n; i++) {
        double a = f[i].weight - weight, b = f[i].colour - colour;
        f[i].d = a * a + b * b;
    }
    qsort(f, n, sizeof *f, nearer);
    for (int i = 0; i < k; i++) apples += f[i].name[0] == 'a';
    return apples * 2 > k ? "apple" : "orange";
}

int main(void) {
    printf("160 g, greenish: %s\n", guess(16, 3, 3));
    printf("160 g, orange:   %s\n", guess(16, 8, 3));
}
```

```output
160 g, greenish: apple
160 g, orange:   orange
```

There's no learning at all: the examples *are* the program. k odd, so there's no tie. A small k is nervous (one wrong example decides), and a large one is sluggish. With millions of points, comparing with all is too slow, so there are [spatial indexes](geometry.md) and vector databases.

## Union–find

A third kind: nobody mentions distance, you only hear *"A and B belong together"*, "C and D", "B and C". Which groups result?

The trick: each group has a **boss**. At first, everyone is their own boss. When two are joined, one group's boss gets the other as boss.

```c
#include <stdio.h>

int boss[8];
int find(int x) {                                   /* who's at the very top? */
    while (boss[x] != x) x = boss[x] = boss[boss[x]];   /* and shorten the way for next time */
    return x;
}
int join(int a, int b) {
    a = find(a); b = find(b);
    if (a == b) return 0;                           /* already together */
    boss[b] = a;
    return 1;
}

int main(void) {
    int pairs[][2] = {{0, 1}, {2, 3}, {1, 3}, {5, 6}, {0, 2}}, groups = 8;
    for (int i = 0; i < 8; i++) boss[i] = i;
    for (int i = 0; i < 5; i++) {
        int new = join(pairs[i][0], pairs[i][1]);
        groups -= new;
        printf("%d-%d: %s, %d groups\n", pairs[i][0], pairs[i][1], new ? "joined" : "were already together", groups);
    }
    printf("0 and 3 together? %s   3 and 5? %s\n", find(0) == find(3) ? "yes" : "no", find(3) == find(5) ? "yes" : "no");
}
```

```output
0-1: joined, 7 groups
2-3: joined, 6 groups
1-3: joined, 5 groups
5-6: joined, 4 groups
0-2: were already together, 4 groups
0 and 3 together? yes   3 and 5? no
```

"Were already together" is worth its weight in gold: the pair closes a *circle*. Kruskal's algorithm for the cheapest network uses exactly this ([graphs](graphs.md)). How it becomes almost free is in [the chapter before](advanced-structures.md).

If all connections are known from the beginning, a DFS per group does the same ([islands](search-by-hand.md)). Union–find is for when they arrive one after another.

## Groups without k

Join the two closest points, then the next closest pair, and so on, with union–find. Stop when the next distance is too large, or when k groups are left. That's Kruskal's algorithm, stopped early, and is called **single-linkage clustering**. It finds long, curved groups too, but one chain of stray points can glue two groups together. **DBSCAN** guards against this: only points with enough neighbours count as the core of a group, and the rest is *noise*.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Clustering | Finding groups without labels |
| Classification | Giving a label from known examples |
| Centroid | Centre of a group: the average |
| k-means, k-NN | k groups; k neighbours vote |
| Elbow method | Choosing k where improvement levels off |
| Union–find, DSU | Joining groups and asking for them |
| Representative | The "boss" who stands for the group |
| DBSCAN | Grouping by density, with noise |

## Exercises

1. Do k-means by hand: `1 2 3 10 11 12`, k = 2, starting centres 1 and 2.
2. What happens with k = 6 for six points? Why is "smaller distance" alone therefore no good way of choosing k?
3. Which of the three: (a) is this mail spam, given 1000 sorted ones? (b) into which five price groups should we divide customers? (c) which accounts belong to one person, if they share a phone number or a card?
4. In the union–find program, print all groups with their members.

<details><summary>Answers</summary>

1. Round 1: `1 | 2 3 10 11 12`, centres 1 and 7.6. Round 2: `1 2 3 | 10 11 12`, centres 2 and 11. Round 3: no change.
2. Every point is its own centre, distance 0. It always gets smaller with more groups; one looks for where it stops helping *much*.
3. k-NN (or another classifier); k-means; union–find.
4. For each x: print x under `find(x)`.

</details>

## Going deeper

- "Visualizing K-Means Clustering", Naftali Harris: place the centres yourself, and watch it fail.
- scikit-learn's page "Comparing different clustering algorithms": one picture says it all.
