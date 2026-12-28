# Dynamic programming, step by step

Dynamic programming has a terrible reputation and rests on a very small idea: **don't calculate the same thing twice. Write it down.** This chapter builds it up from stairs you could climb by hand. The [next one](dynamic-programming.md) gives the general procedure.

## Stairs

You climb stairs, taking 1 or 2 steps at a time. How many different ways are there to the 5th step?

First small ones by hand:

```text
1 step:   1                                    → 1 way
2 steps:  1+1, 2                               → 2 ways
3 steps:  1+1+1, 1+2, 2+1                      → 3 ways
4 steps:  1+1+1+1, 1+1+2, 1+2+1, 2+1+1, 2+2    → 5 ways
```

Listing quickly becomes too much. So ask the question on which all of DP rests: **what was the last move?**

You stand on step 5. You came either from step 4 (one step) or from step 3 (two). There's no third possibility. So:

```text
ways(5) = ways(4) + ways(3) = 5 + 3 = 8
```

And in general, `ways(n) = ways(n-1) + ways(n-2)`. You've turned a large question into two smaller ones *of the same kind*. That's half of dynamic programming.

## The trap

Written as a program, it's one line. But look at what happens:

```text
                    ways(5)
              ways(4)      ways(3)
          ways(3) ways(2)  ways(2) ways(1)
       ways(2) ways(1)
```

`ways(3)` is calculated twice, `ways(2)` three times. For 50 stairs that's *billions* of calls for only 50 different questions. The other half of DP: **write each answer down.**

```c
#include <stdio.h>

long long calls;

long long slow(int n) {                        /* 1. just as we thought of it */
    calls++;
    if (n <= 2) return n;
    return slow(n - 1) + slow(n - 2);
}

long long note[100];                           /* 0 = not known yet */
long long memo(int n) {                        /* 2. the same, with a notebook */
    calls++;
    if (n <= 2) return n;
    if (note[n]) return note[n];               /* already written down? */
    return note[n] = memo(n - 1) + memo(n - 2);
}

long long table(int n) {                       /* 3. fill the notebook from the front */
    long long ways[100] = {0, 1, 2};
    for (int i = 3; i <= n; i++) { calls++; ways[i] = ways[i - 1] + ways[i - 2]; }
    return ways[n];
}

int main(void) {
    calls = 0; printf("slow:  %lld ways,", slow(35)); printf(" %lld calls\n", calls);
    calls = 0; printf("memo:  %lld ways,", memo(35)); printf(" %lld calls\n", calls);
    calls = 0; printf("table: %lld ways,", table(35)); printf(" %lld steps\n", calls);
}
```

```output
slow:  14930352 ways, 18454929 calls
memo:  14930352 ways, 67 calls
table: 14930352 ways, 33 steps
```

These are the two forms you'll hear about:

- **Memoisation** (*top-down*): recursion plus a notebook. Begin with this one. It's your thought, unchanged.
- **Tabulation** (*bottom-up*): fill a table, beginning with the smallest.

They're the same thing. The rule for turning the first into the second: the notebook becomes the table, and the loop runs in an order in which what you need is already there.

## Houses: choosing something

Along a street stand houses with amounts of money. You want as much as possible, but may not take two *neighbouring* houses.

```text
house     1   2   3   4   5
money     2   7   9   3   1
```

Trying all selections: 2⁵. So again: **what's the last decision?** At house 5: take it or leave it.

- *Leave it*: then it's worth what the best of houses 1–4 is worth.
- *Take it*: 1 + the best of houses 1–3 (4 is forbidden).

The better one counts: `best(i) = max( best(i-1), money(i) + best(i-2) )`.

Fill in the table by hand:

```text
house        1    2    3              4               5
leave it     0    2    7              11              11
take it      2    7    9+2 = 11       3+7 = 10        1+11 = 12
best         2    7    11             11              12
```

Answer: 12 (houses 1, 3, 5). Notice what `best(3)` means *in words*: "the most I can get from the first 3 houses". If you can't say this sentence, don't write any code yet. It's by far the most common reason for getting stuck.

## Paths: a table with two directions

A robot goes from the top left to the bottom right, only right or down. `#` is blocked. How many ways?

Last move: it came from the left or from above. So each cell is the left one plus the one above.

```c
#include <stdio.h>

int main(void) {
    const char *map[4] = {".....", "..#..", ".....", "#...."};
    int ways[4][5] = {0};
    for (int y = 0; y < 4; y++) {
        for (int x = 0; x < 5; x++) {
            if (map[y][x] == '#') ways[y][x] = 0;
            else if (y == 0 && x == 0) ways[y][x] = 1;           /* the beginning */
            else ways[y][x] = (y > 0 ? ways[y - 1][x] : 0) + (x > 0 ? ways[y][x - 1] : 0);
            printf("%4d", ways[y][x]);
        }
        printf("\n");
    }
}
```

```output
   1   1   1   1   1
   1   2   0   1   2
   1   3   3   4   6
   0   3   6  10  16
```

Check a few cells by hand. As soon as you *see* how the numbers flow through the table, you've got it.

## The rucksack

The most famous one. The bag holds 5 kg:

```text
tea     1 kg   worth 1
book    3 kg   worth 4
camera  4 kg   worth 5
```

Greedy fails here: the camera (best value) + tea = 6. Is that the best? Last decision: do I take the *last* item? Now the answer depends on *two* things: which items are still allowed, and how much space is left. So the table has two directions.

```c
#include <stdio.h>

int max(int a, int b) { return a > b ? a : b; }

int main(void) {
    const char *name[] = {"-", "tea", "book", "camera"};
    int kg[] = {0, 1, 3, 4}, worth[] = {0, 1, 4, 5};
    int best[4][6] = {0};                       /* best[i][w]: first i items, w kg of space */
    printf("%-14s", "space:"); for (int w = 0; w <= 5; w++) printf("%3d", w); printf("\n");
    for (int i = 1; i <= 3; i++) {
        printf("%-14s", name[i]);
        for (int w = 0; w <= 5; w++) {
            best[i][w] = best[i - 1][w];                                       /* leave it */
            if (kg[i] <= w) best[i][w] = max(best[i][w], worth[i] + best[i - 1][w - kg[i]]);   /* take it */
            printf("%3d", best[i][w]);
        }
        printf("\n");
    }
}
```

```output
space:          0  1  2  3  4  5
tea             0  1  1  1  1  1
book            0  1  1  4  5  5
camera          0  1  1  4  5  6
```

Read one cell aloud: row *book*, space 4: "with tea and book and 4 kg of space, 5 is possible". Where does it come from? Take the book (4) + the best with only tea and 1 kg (1).

## The five questions

For every DP problem, on paper, in this order:

1. **What was the last decision?** (last step, last house, last item, last letter)
2. **What does `f(…)` mean, as a sentence?** The parameters are everything the answer depends on.
3. **How does it follow from smaller ones?** Usually `max`, `min` or `+` over the possible decisions.
4. **What's the smallest case**, known without calculating?
5. Write the recursion, *test it with small numbers*, then add the notebook. Only then, and only if you need it, write the table.

How do you recognise DP? "How many ways", "the largest / smallest / longest …", decisions one after another, and trying everything would be exponential.

## Jargon you can now read

| Term | Meaning |
|---|---|
| DP | Dynamic programming |
| Memoisation, top-down | Recursion with a notebook |
| Tabulation, bottom-up | Table, filled from the smallest |
| State | What `f` depends on |
| Transition, recurrence | How a state follows from smaller ones |
| Base case | Known without calculating |
| Overlapping subproblems | The same question comes up repeatedly |

## Exercises

1. Stairs with 1, 2 or 3 steps at a time. Write down the rule and the values up to 6.
2. Do the house table by hand for `5 1 1 5`.
3. Coins 1, 3, 4. Fill in by hand: the fewest coins for each amount from 0 to 6.
4. In the grid, each cell now costs something, and you want the *cheapest* way. What changes?
5. Close the page, and write the stairs program in all three forms.

<details><summary>Answers</summary>

1. ways(n) = ways(n−1) + ways(n−2) + ways(n−3): 1, 2, 4, 7, 13, 24.
2. 5, 5, 6, 10. (Houses 1 and 4.)
3. 0, 1, 2, 1, 1, 2, 2. For 6: last coin 3, plus the best for 3.
4. `cost(cell) = own + min(left, above)`. Same table, `min` instead of `+`. At the edge there's only one of the two.

</details>

## Going deeper

- *Grokking Algorithms*, Aditya Bhargava, the chapter on the rucksack.
- AtCoder's "Educational DP Contest": problems A to E are exactly this chapter.
