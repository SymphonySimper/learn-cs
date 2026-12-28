# Greedy algorithms

A **greedy** algorithm always takes what looks best right now and never reconsiders. It is the simplest strategy there is, and very fast. The only problem is that it is often wrong. The skill lies in knowing when it is right.

## When greed fails

Give change for 6 with coins of 4, 3 and 1, using as few coins as possible. Greedy takes 4, 1, 1: three coins. The best is 3, 3. With the usual coins (1, 2, 5, 10, 20, 50) greedy is always optimal, because they were chosen that way.

So a greedy algorithm needs a proof. Tests on a few examples will fool you.

## When it works: choosing meetings

You have one room and many requests, each with a start and an end. Fit in as many as possible. Which rule is right?

- Earliest start first? One long early meeting blocks everything. Wrong.
- Should the shortest come first? A short one can overlap two longer ones that would fit together. Wrong.
- **The earliest end first.** This is right.

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct { int start, end; } Slot;
int by_end(const void *a, const void *b) {
    return ((const Slot *)a)->end - ((const Slot *)b)->end;
}

int main(void) {
    Slot s[] = {{0, 6}, {1, 4}, {3, 5}, {5, 7}, {3, 9}, {5, 9}, {8, 11}, {12, 16}};
    int n = sizeof s / sizeof *s, free_from = 0, count = 0;
    qsort(s, n, sizeof *s, by_end);
    for (int i = 0; i < n; i++)
        if (s[i].start >= free_from) {
            printf("%d-%d  ", s[i].start, s[i].end);
            free_from = s[i].end;
            count++;
        }
    printf("(%d meetings)\n", count);
}
```

```output
1-4  5-7  8-11  12-16  (4 meetings)
```

**The proof** shows a pattern you can reuse, the **exchange argument**. Take any best solution. Replace its first meeting by the one that ends earliest. That one ends no later, so nothing after it is disturbed, and the count is the same. Repeat this for the second meeting, and so on. So the greedy solution is as good as the best.

## The two properties

Greedy is right if the problem has

1. the **greedy choice property**: some best solution contains the greedy choice;
2. **optimal substructure**: after the choice, what remains is a smaller problem of the same kind, and its best solution completes the whole.

If only the second holds, you need dynamic programming.

## Classics

**Huffman coding**: always merge the two rarest symbols. (See information theory.)

**Kruskal and Prim**: always take the cheapest edge that makes sense.

**Dijkstra**: always finish the nearest node.

**Fractional knapsack**: fill a bag with goods that can be cut, such as gold dust. Take the highest value per kilogram first. If items *cannot* be cut, this fails, and the problem becomes hard.

**Scheduling with deadlines**: to make the largest delay as small as possible, do the earliest deadline first.

**Loading ships**: to use few ships, sort and fill. Which brings us to approximation.

## Good enough

Sometimes greedy is not optimal but provably close. **Bin packing** (fit items into as few boxes as possible) is a hard problem. "Sort by size descending, and put each item into the first box with room" never needs more than about 11/9 of the optimum, plus a little. For a cloud scheduler that packs containers onto machines, that is fine, and it is fast.

**Set cover** (choose as few sets as possible to cover everything): always take the set that covers most of what is missing. This is within a factor of about ln n of the best, and it has been proved that no fast algorithm can do essentially better, unless P = NP.

## Greedy against an unknown future

An **online** algorithm must decide without knowing what comes. Shall I rent skis for 10 a day or buy them for 100? If you knew how often you will ski, it would be easy. Rule: rent until you have spent the price of buying, then buy. You never pay more than twice what a prophet would have paid.

This ratio against the prophet is the **competitive ratio**. The rule returns in systems: how long should a lock spin before it sleeps? As long as going to sleep and waking would cost.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Greedy | Take the best immediate choice, never look back |
| Exchange argument | Proof by swapping your choice into a best solution |
| Optimal substructure | Best solutions contain best solutions of parts |
| Approximation ratio | How far from the best it can be, at most |
| Online algorithm | Decides before it has seen everything |
| Competitive ratio | An online algorithm against one that knows the future |

## Exercises

1. You drive 1000 km, and a full tank lasts 300 km. Given the positions of all filling stations, how do you stop as rarely as possible? Prove it.
2. Jobs with a duration and a weight run one after another. In which order is the sum of weight × completion time smallest?
3. Find coins for which greedy change needs more than twice as many coins as necessary.

<details><summary>Answers</summary>

1. Drive to the last station you can reach. Exchange: any solution's first stop can be moved to that one without harm.
2. By weight / duration, descending (Smith's rule). Swap two neighbours that are in the wrong order, and see that the sum falls.
3. Coins 1, 10, 15 and the amount 20: greedy takes 15 + 5 × 1, six coins, instead of 2.

</details>

## Going deeper

- *Algorithm Design*, Kleinberg and Tardos, chapter 4.
- *Algorithms*, Jeff Erickson, chapter 4.
