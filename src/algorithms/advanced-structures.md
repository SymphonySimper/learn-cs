# Range queries, tries and disjoint sets

Three small structures that solve problems which look as if they needed much more.

## Disjoint sets (union–find)

You have n items and learn, one by one, that some belong together. At any time, you want to know: are a and b in the same group?

Each group is a tree in which items point to a parent, and the root is the name of the group. Two improvements make it nearly free:

- **Path compression**: when you walk to the root, point everything you passed directly to it.
- **Union by size**: hang the smaller tree under the larger.

```c
#include <stdio.h>

static int parent[100], size[100];

int find(int x) {
    while (parent[x] != x) x = parent[x] = parent[parent[x]];   /* halve the path */
    return x;
}

int unite(int a, int b) {
    a = find(a); b = find(b);
    if (a == b) return 0;
    if (size[a] < size[b]) { int t = a; a = b; b = t; }
    parent[b] = a;
    size[a] += size[b];
    return 1;
}

int main(void) {
    for (int i = 0; i < 100; i++) { parent[i] = i; size[i] = 1; }
    struct { int w, a, b; } edge[] = {          /* sorted by weight: Kruskal */
        {1, 0, 1}, {2, 1, 2}, {3, 0, 2}, {4, 3, 4}, {5, 2, 3}, {9, 0, 4}};
    int total = 0;
    for (int i = 0; i < 6; i++)
        if (unite(edge[i].a, edge[i].b)) {
            printf("cable %d-%d (%d)\n", edge[i].a, edge[i].b, edge[i].w);
            total += edge[i].w;
        }
    printf("total %d\n", total);
}
```

```output
cable 0-1 (1)
cable 1-2 (2)
cable 3-4 (4)
cable 2-3 (5)
total 12
```

The cost per operation is O(α(n)), where α is the inverse of the Ackermann function. It is below 5 for any n that fits in the universe. So call it constant.

It is used for minimum spanning trees, for finding connected areas in images, in type inference inside compilers ("these two types must be the same"), for percolation, and for merging duplicate accounts.

What it cannot do is separate groups again.

## Segment trees

An array, and two operations in any order: change an item, and ask for the sum (or minimum, maximum …) of a range. Prefix sums answer in O(1), but each change costs O(n). The plain array is the other way round. A **segment tree** does both in O(log n).

Each node stores the result for a range, and its children for the two halves:

```text
 index:        1:[0..7]
          2:[0..3]    3:[4..7]
       4:[0,1] 5:[2,3] 6:[4,5] 7:[6,7]
       8  9   10 11   12 13   14 15      <- the leaves are the array
```

Any range consists of at most 2 log n nodes. Changing a leaf updates only its ancestors.

```c
#include <limits.h>
#include <stdio.h>

enum { N = 8 };                      /* a power of two */
static int t[2 * N];

int min(int a, int b) { return a < b ? a : b; }

void set(int i, int v) {
    for (t[i += N] = v; i > 1; i /= 2) t[i / 2] = min(t[i], t[i ^ 1]);
}

int range_min(int l, int r) {        /* from l up to, not including, r */
    int best = INT_MAX;
    for (l += N, r += N; l < r; l /= 2, r /= 2) {
        if (l & 1) best = min(best, t[l++]);
        if (r & 1) best = min(best, t[--r]);
    }
    return best;
}

int main(void) {
    int a[N] = {5, 2, 8, 6, 3, 9, 1, 7};
    for (int i = 0; i < N; i++) set(i, a[i]);
    printf("%d %d\n", range_min(2, 6), range_min(0, 8));
    set(4, 10);
    printf("%d\n", range_min(2, 6));
}
```

```output
3 1
6
```

It works for any **associative** operation: sum, minimum, gcd, matrix product, "longest run of ones". Here you see again how useful that dry word from the first chapter is. With **lazy propagation** you can even change whole ranges in O(log n): leave a note at a node, and pass it down only when somebody goes there.

A **Fenwick tree** (binary indexed tree) does sums with n numbers and two loops of three lines. Index i is responsible for a run whose length is the lowest set bit of i:

```c
void add(int *f, int n, int i, int d) { for (; i <= n; i += i & -i) f[i] += d; }
int sum(const int *f, int i) { int s = 0; for (; i > 0; i -= i & -i) s += f[i]; return s; }
```

A **sparse table** answers range minimum in O(1) if nothing ever changes: store the minimum of every run of length 1, 2, 4, 8 … Any range is covered by two overlapping runs, and overlapping does no harm for a minimum (it is idempotent).

## Bitsets and tries of bits

A **bitset** stores membership of small integers, 64 per word. Intersections run at many gigabytes per second. For sparse sets, **Roaring bitmaps** divide the numbers into blocks of 65,536 and choose the best form for each: a list, a bitmap, or runs. Search engines and analytic databases use them for filters.

A **binary trie** over the bits of numbers finds the longest common prefix, which is what an internet router does for every packet. A **hash array mapped trie** (HAMT) branches by 5 bits of the hash at a time. It gives immutable maps with structural sharing, as in Clojure and Scala.

## How to choose

| Problem | Structure |
|---|---|
| Groups only ever merge | union–find |
| Range sums, no changes | prefix sums |
| Range sums with changes | Fenwick tree |
| Any associative range query, with changes | segment tree |
| Range minimum, no changes | sparse table |
| Prefix lookup of words or addresses | trie |
| Set operations on integers | bitset, Roaring bitmap |

## Jargon you can now read

| Term | Meaning |
|---|---|
| DSU, union–find | Disjoint set union |
| α(n), inverse Ackermann | "Constant" for all practical purposes |
| Lazy propagation | Postponing updates until needed |
| Lowbit, `x & -x` | The lowest set bit |
| LPM | Longest prefix match |
| HAMT | The tree behind immutable hash maps |

## Exercises

1. An image has black and white pixels. Count the connected black areas with union–find.
2. Which of these can a segment tree handle: average, median, product, "is the range sorted"?
3. How do you support undoing the last `unite`?

<details><summary>Answers</summary>

1. Unite each black pixel with its black right and lower neighbours. Count the roots.
2. Average: yes, as sum and count. Product: yes. Sorted: yes, by storing the first and last value and a flag. Median: no, not directly, because two medians do not give the median of the union.
3. Leave out path compression (union by size still gives O(log n)) and keep a stack of changes.

</details>

## Going deeper

- cp-algorithms.com, clear articles with code on all of these.
- *Competitive Programmer's Handbook*, Antti Laaksonen. Free PDF.
