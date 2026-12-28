# Problem patterns and a practice path

You don't get better at algorithms by reading about them, any more than at swimming. This chapter gives you the ten patterns behind most problems in interviews and in **competitive programming**: contests in which you solve small, exact problems against the clock. It also gives you a path through them in small steps.

## How to practise

1. **Read twice.** Do the example *by hand*. Many mistakes are misreadings.
2. **Look at n.** It betrays the speed expected: n = 20 → 2ⁿ is fine; 5000 → n²; 200,000 → n log n.
3. **Say the slow solution.** Then: what's calculated again and again?
4. **Think for 30 minutes, then look at the solution.** That isn't cheating, it's how you learn new patterns. But: close it, and write it *yourself* from memory.
5. **Again after three days, and after two weeks.** This is the step everyone skips, and the one that works.
6. Keep a list with one line per problem: "*signal* → *idea*". It's worth more than the code.

Half an hour a day beats five hours on Sunday. Choose problems you solve about half of the time. And getting stuck isn't proof that you lack talent. It's what the exercise feels like.

## The patterns

### 1. Look it up: hash table

*"Are there two numbers that add up to 10?"* Slow: all pairs. Better: walk through once, and for each x ask "have I seen 10 − x?" → O(n). You recognise it by words like "seen before", "how often", or "a pair that …".

### 2. Two pointers

In a *sorted* array: one at the left, one at the right. Sum too small → left one goes right. Too large → right one goes left. Signal: sorted + pair.

### 3. Sliding window

*"The longest piece without repetition."* A window over the array. Extend on the right; if it breaks the rule, shrink on the left. Each item enters once and leaves once: O(n). Signal: *contiguous* piece, longest/shortest.

### 4. Prefix sums

*"The sum from i to j", asked 100,000 times.* Calculate running totals once. Then each answer is one subtraction: `total[j] − total[i−1]`.

### 5. Kadane

*"The largest sum of a contiguous piece."* A tiny DP: the best piece *ending here* is either this item alone, or attached to the best ending just before.

### 6. Monotonic stack

*"For each day: how long until it's warmer?"* On the stack lie the days still waiting for an answer. A warm day answers all the colder ones on top. You recognise it by the words "the next larger" or "the next smaller".

### 7. Binary search on the answer

*"What's the smallest speed at which we finish in time?"* Can you *check* a given speed easily? And if it's enough, is every greater one enough too? Then keep halving the range.

### 8. BFS and DFS

"Fewest moves", "how many regions", "can I reach". The graph is often hidden: *states* of a puzzle are nodes.

### 9. Trying everything, in an orderly way

All subsets, all orders: backtracking. For subsets with n ≤ 20, a number is a set: bit i = "item i is in".

### 10. Dynamic programming

"How many ways", "best value", decisions one after another. The five questions from [step by step](dp-by-hand.md).

Six of them, in code you can learn from:

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    /* 2. two pointers: which two add up to 10? */
    int s[] = {1, 2, 4, 6, 9, 11}, l = 0, r = 5;
    while (s[l] + s[r] != 10) { if (s[l] + s[r] < 10) l++; else r--; }
    printf("pair: %d + %d\n", s[l], s[r]);

    /* 3. sliding window: longest piece without a repeated letter */
    const char *t = "abcabcbb"; int last[128], from = 0, longest = 0;
    memset(last, -1, sizeof last);
    for (int i = 0; t[i]; i++) {
        if (last[(int)t[i]] >= from) from = last[(int)t[i]] + 1;     /* jump past the first one */
        last[(int)t[i]] = i;
        if (i - from + 1 > longest) longest = i - from + 1;
    }
    printf("window: %d\n", longest);

    /* 4. prefix sums, 5. Kadane */
    int a[] = {-2, 1, -3, 4, -1, 2, 1, -5, 4}, total[10] = {0}, here = 0, best = a[0];
    for (int i = 0; i < 9; i++) {
        total[i + 1] = total[i] + a[i];
        here = here > 0 ? here + a[i] : a[i];                         /* attach, or begin anew */
        if (here > best) best = here;
    }
    printf("sum of positions 3..6: %d, largest piece: %d\n", total[7] - total[3], best);

    /* 6. monotonic stack: days until it gets warmer */
    int warm[] = {20, 18, 17, 21, 19, 25}, wait[6] = {0}, stack[6], top = 0;
    for (int day = 0; day < 6; day++) {
        while (top && warm[day] > warm[stack[top - 1]]) { top--; wait[stack[top]] = day - stack[top]; }
        stack[top++] = day;
    }
    printf("warmer in:"); for (int i = 0; i < 6; i++) printf(" %d", wait[i]);

    /* 7. binary search on the answer: smallest speed to eat all piles in 8 hours, one pile per hour at most */
    int pile[] = {3, 6, 7, 11}, low = 1, high = 11;
    while (low < high) {
        int speed = (low + high) / 2, hours = 0;
        for (int i = 0; i < 4; i++) hours += (pile[i] + speed - 1) / speed;    /* round up */
        if (hours <= 8) high = speed; else low = speed + 1;
    }
    printf("\nspeed: %d\n", low);
}
```

```output
pair: 1 + 9
window: 3
sum of positions 3..6: 6, largest piece: 6
warmer in: 3 2 1 2 1 0
speed: 4
```

## The path

CSES (cses.fi/problemset, free) has the best-ordered collection. The names below are problems there. Any language is allowed.

| Weeks | Read | Solve | You can move on when |
|---|---|---|---|
| 1–2 | [Big O](big-o.md), [sequences](sequences.md) | *Weird Algorithm, Missing Number, Repetitions, Increasing Array* | loops and arrays no longer feel strange |
| 3–4 | [sorting by hand](sorting-by-hand.md), [sorting](sorting.md), [hash tables](hash-tables.md) | *Distinct Numbers, Apartments, Ferris Wheel, Sum of Two Values* | you think "would sorting help?" by yourself |
| 5–6 | patterns 2–7 above | *Maximum Subarray Sum, Playlist, Static Range Sum Queries, Nearest Smaller Values, Factory Machines* | you name the pattern before you write |
| 7 | [recursion](recursion.md), [trees by hand](trees-by-hand.md), [trees](trees.md) | *Creating Strings, Apple Division, Subordinates* | you trust the smaller call |
| 8–9 | [BFS and DFS by hand](search-by-hand.md), [graphs](graphs.md) | *Counting Rooms, Labyrinth, Building Roads, Message Route, Course Schedule* | you write both from memory in 10 minutes |
| 10–12 | [DP by hand](dp-by-hand.md), [dynamic programming](dynamic-programming.md) | *Dice Combinations, Minimizing Coins, Grid Paths, Book Shop, Edit Distance* | you can say what `f` means in one sentence |
| 13–14 | [heaps](heaps.md), [greedy](greedy.md), [grouping](grouping.md) | *Movie Festival, Shortest Routes I, Road Construction* | |
| then | [advanced structures](advanced-structures.md), [strings](strings.md) | *Dynamic Range Sum Queries, String Matching*; first contests | |

The weeks are a guess for half an hour a day. If something takes twice as long, that's fine. If you can already do it, jump.

**Contests** (Codeforces, AtCoder's Beginner Contests): two hours, several problems of rising difficulty. Afterwards solve *one more* than you managed (**upsolving**); that's where the progress comes from. It trains quick and exact thinking. It doesn't train clean code, so don't carry the one-letter variables over into your job.

## Judges and their verdicts

| Verdict | Means | Look at |
|---|---|---|
| **WA** wrong answer | wrong for some input | n = 1, all equal, negative, overflow (`long long`!) |
| **TLE** time limit | too slow | the complexity, not the details |
| **RE** runtime error | crash | index out of range, division by 0, recursion too deep |
| **MLE** memory limit | too much memory | does the table really need all rows? |

If you can't find an error: write the *slow, certainly correct* solution, create small random inputs, and compare until they differ (**stress test**). This helps in the job too.

"Give the answer modulo 10⁹ + 7" only means that the number would be too large. Take the remainder after each step ([number theory](../maths/number-theory.md)).

## Jargon you can now read

| Term | Meaning |
|---|---|
| DSA | Data structures and algorithms |
| CP | Competitive programming |
| Prefix sum | Running total |
| Sliding window | Moving contiguous piece |
| Monotonic stack | Stack that stays sorted |
| Bitmask | Number whose bits are a set |
| AC, WA, TLE, MLE | Accepted; wrong; too slow; too much memory |
| Upsolving | Solving after the contest what you didn't manage in it |
| Editorial | The official explanation |
| Rating | Points for playing strength, as in chess |

## Exercises

1. Which pattern? (a) shortest piece with a sum of at least 100, all numbers positive; (b) number of ways to pay 50 cents; (c) fewest knight's moves from one square to another; (d) three numbers with sum 0.
2. Two pointers need sorted data. What does it cost if it isn't, and when is the hash table better?
3. Do the first four problems of the path. Write one line for each: signal → idea.

<details><summary>Answers</summary>

1. (a) sliding window; (b) DP; (c) BFS, squares are nodes; (d) sort, then for each number two pointers over the rest, n².
2. Sorting costs n log n. The hash table needs only n steps, but n memory, and it keeps the original positions.

</details>

## Going deeper

- *Competitive Programmer's Handbook*, Antti Laaksonen. Free PDF, made to go with CSES, short and clear.
- *Guide to Competitive Programming*, by the same author, more detailed.
- usaco.guide: free, ordered by level.
- neetcode.io: if it's for interviews.
