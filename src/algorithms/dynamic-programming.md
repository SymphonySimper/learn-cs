# Dynamic programming

If this is new to you, begin with [step by step](dp-by-hand.md).

**Dynamic programming** (DP) means: solve each subproblem once, and store the answer. The name was chosen in the 1950s to sound impressive and says nothing about the method. It turns many exponential problems into polynomial ones. People find it hard because they try to guess the table. There is a procedure instead.

## The procedure

1. **Imagine recursive choices.** What is the *last* (or first) decision? List its options.
2. **Name the subproblem** precisely in words: "f(i) is the best … using only the first i …". This is the crucial step.
3. **Write the recurrence**, trying all options for that decision.
4. **Base cases.**
5. **Store results** (memoisation), or fill a table in an order in which everything needed is already there.
6. If you need the solution and not only its value, remember which option won.

## Example: coins

Fewest coins for an amount, with coins 1, 3 and 4. *Last decision:* which coin was last? *Subproblem:* f(a) = fewest coins for the amount a.

\\[ f(a) = 1 + \min_c f(a - c), \quad f(0) = 0 \\]

```c
#include <stdio.h>

int main(void) {
    int coins[] = {1, 3, 4}, best[101] = {0}, last[101] = {0};
    for (int a = 1; a <= 100; a++) {
        best[a] = 1 << 30;
        for (int i = 0; i < 3; i++) {
            int c = coins[i];
            if (c <= a && best[a - c] + 1 < best[a]) {
                best[a] = best[a - c] + 1;
                last[a] = c;
            }
        }
    }
    printf("6 needs %d:", best[6]);
    for (int a = 6; a > 0; a -= last[a]) printf(" %d", last[a]);
    printf("\n100 needs %d\n", best[100]);
}
```

```output
6 needs 2: 3 3
100 needs 25
```

Top-down (recursion with a memo) and bottom-up (a table) do the same. The first is easier to write and computes only what is needed. The second has no recursion depth and is faster.

You can also see DP as **shortest paths in a DAG**: subproblems are nodes, decisions are edges.

## Example: knapsack

Items have weights and values, the bag holds W, and items cannot be cut. *Last decision:* take item i or not. *Subproblem:* f(i, w) = best value with the first i items and capacity w.

\\[ f(i, w) = \max(f(i-1, w),\\; v_i + f(i-1, w - w_i)) \\]

That is n · W steps. It looks polynomial, but W is a *number*, and a number of 60 bits can be 10¹⁸. This is called **pseudo-polynomial**. Each row needs only the one before, so a single row is enough if you go through w from large to small.

## Example: edit distance

How many insertions, deletions and replacements turn one word into another? *Last decision:* what happens to the last characters? *Subproblem:* f(i, j) = distance between the first i characters of a and the first j of b.

- Last characters equal: f(i−1, j−1).
- Otherwise 1 + the smallest of: replace f(i−1, j−1), delete f(i−1, j), insert f(i, j−1).

```c
#include <stdio.h>
#include <string.h>

int min3(int a, int b, int c) { int m = a < b ? a : b; return m < c ? m : c; }

int distance(const char *a, const char *b) {
    int n = strlen(a), m = strlen(b);
    int d[n + 1][m + 1];
    for (int i = 0; i <= n; i++) d[i][0] = i;
    for (int j = 0; j <= m; j++) d[0][j] = j;
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= m; j++)
            d[i][j] = min3(d[i - 1][j - 1] + (a[i - 1] != b[j - 1]),
                           d[i - 1][j] + 1, d[i][j - 1] + 1);
    return d[n][m];
}

int main(void) {
    printf("%d %d\n", distance("kitten", "sitting"), distance("recieve", "receive"));
}
```

```output
3 2
```

This table is behind spell checkers, `diff` (which looks for the **longest common subsequence**), and the alignment of DNA.

## Common shapes

| Shape | Subproblem | Examples |
|---|---|---|
| Prefix | first i items | coins, longest rising subsequence |
| Two prefixes | first i of a, first j of b | edit distance, diff |
| Interval | items i to j | matrix chain, best parsing |
| Prefix + budget | first i items, w left | knapsack |
| Tree | subtree of node v | best selection in a hierarchy |
| Subset (bitmask) | set S already visited, now at v | travelling salesman for n ≤ 20: 2ⁿ · n² instead of n! |
| State machine | day i, in state s | trading with a cooldown |

## Where you meet it

- It is used in `git diff`, spell checking and DNA alignment.
- Breaking paragraphs into good lines (TeX).
- **Viterbi**: the most likely sequence of hidden states, in radio and speech recognition.
- Database query optimisers choosing the order of joins.
- **Reinforcement learning**: "the value of a state is the best reward now plus the value of the next state" is a DP recurrence, named after Bellman, who invented all this.
- Image resizing that respects content (**seam carving**).

## When is it possible?

You need **optimal substructure** (best solutions are made of best solutions) and **overlapping subproblems**, few enough to store. Counter-example for the first: the *longest* simple path in a graph. The longest path from A to C through B is not made of the longest A–B and B–C paths, since those may share nodes.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Memoisation / tabulation | Store on demand, top-down / fill a table, bottom-up |
| Recurrence, transition | How a state depends on others |
| State | What describes a subproblem |
| Overlapping subproblems | The same ones needed again and again |
| Pseudo-polynomial | Polynomial in the *value* of a number, not its length |
| Levenshtein distance | Edit distance |
| Bellman equation | The recurrence of optimal decisions |

## Exercises

1. A thief may not rob two neighbouring houses. Given the values, find the maximum.
2. In how many ways can you go from the upper left to the lower right of a grid, moving only right and down, with some cells blocked?
3. Find the longest strictly rising subsequence of an array, first in O(n²).
4. Split a text without spaces into dictionary words, if possible.

<details><summary>Answers</summary>

1. f(i) = max(f(i−1), v_i + f(i−2)). Two variables are enough.
2. ways(y, x) = ways(y−1, x) + ways(y, x−1), and 0 for blocked cells.
3. f(i) = 1 + the largest f(j) with j < i and a[j] < a[i]. In O(n log n): for each length, keep the smallest possible last item, and binary search in that list.
4. ok(i) = there is a j < i with ok(j), and text[j..i] is a word.

</details>

## Going deeper

- *Algorithms*, Jeff Erickson, chapter 3. The best explanation in print.
- The AtCoder Educational DP Contest: 26 problems with rising difficulty.
