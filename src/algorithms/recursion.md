# Recursion and divide and conquer

A recursive function solves a problem by solving smaller versions of the same problem. It is induction turned into code.

## Trust the smaller call

Every recursive function has two parts:

1. **Base case**: so small that the answer is obvious.
2. **Recursive case**: make it smaller, call yourself, and combine.

Do not follow the calls in your head. *Assume* that the smaller call works, and check only that your step is right.

```c
#include <stdio.h>

void hanoi(int n, char from, char to, char spare, int *moves) {
    if (n == 0) return;
    hanoi(n - 1, from, spare, to, moves);   /* the smaller tower out of the way */
    (*moves)++;
    if (n == 3) printf("biggest disc: %c -> %c\n", from, to);
    hanoi(n - 1, spare, to, from, moves);   /* and back on top */
}

int main(void) {
    int moves = 0;
    hanoi(3, 'A', 'C', 'B', &moves);
    printf("%d moves\n", moves);
}
```

```output
biggest disc: A -> C
7 moves
```

The number of moves doubles and adds one with each disc: \\( 2^n - 1 \\).

## What it costs

Each call has a stack frame. A depth of 100,000 can overflow the stack. Recursion is good where the *depth* is small: trees and halving, with depth \\( \log n \\). It is bad for walking along a list of a million items.

**Tail recursion**: if the recursive call is the very last thing, the frame is no longer needed, and the compiler can turn the call into a jump. Functional languages guarantee that. C compilers usually do it at `-O2`. Rust, Java, Python and most JavaScript engines do not promise it.

Any recursion can become a loop with its own stack, on the heap.

## Divide and conquer

Split into independent parts, solve them, combine. The gain comes from the combination being cheaper than solving everything together.

**Fast powers** from the number theory chapter: halve the exponent. **Binary search**: halve the range and throw one half away. **Merge sort** and **quicksort** come in the next chapter.

**Closest pair of points.** Checking all pairs is O(n²). Split by a vertical line, solve both sides, and then look at pairs across the line. Only points within distance d of the line matter, and each has to be compared with a handful of neighbours. This takes O(n log n).

**Karatsuba multiplication.** Multiplying two numbers of n digits takes n² steps at school. Split each number in two halves:

\\[ (a B + b)(c B + d) = ac B^2 + (ad + bc) B + bd \\]

Those are four products of half the size, which gains nothing: \\( T(n) = 4T(n/2) + n = O(n^2) \\). But

\\[ ad + bc = (a+b)(c+d) - ac - bd \\]

uses products that you already have. Three products are enough: \\( O(n^{1.58}) \\). It was found by a 23-year-old student in 1960, a week after a famous mathematician had conjectured that n² was the limit. **Strassen** did the same for matrices, with 7 products in place of 8.

**The fast Fourier transform** (FFT) splits into even and odd positions, and goes from n² to n log n. It is perhaps the most important algorithm of all in practice. The media part covers it.

## Backtracking

For puzzles and constraints: make a choice, go deeper, and if it fails, undo it and try the next. It explores a tree of decisions, depth first.

```c
#include <stdio.h>
#include <stdlib.h>

enum { N = 8 };
static int col[N];              /* the queen in row r is in column col[r] */
static long tried;

int ok(int row) {
    for (int r = 0; r < row; r++)
        if (col[r] == col[row] || abs(col[r] - col[row]) == row - r) return 0;
    return 1;
}

int solve(int row) {
    if (row == N) return 1;
    int found = 0;
    for (col[row] = 0; col[row] < N; col[row]++) {
        tried++;
        if (ok(row)) found += solve(row + 1);   /* prune if not */
    }
    return found;
}

int main(void) {
    int n = solve(0);
    printf("%d solutions, %ld positions tried\n", n, tried);
}
```

```output
92 solutions, 15720 positions tried
```

Putting 8 queens anywhere on 64 squares gives 4.4 billion arrangements. **Pruning**, giving up a branch as soon as it cannot succeed, leaves some thousands. The art lies in noticing failure early:

- Choose the most constrained item first (in Sudoku, the cell with the fewest options).
- After each choice, remove options that have become impossible (**constraint propagation**).
- With a goal to optimise, stop when even the best continuation cannot beat what you have (**branch and bound**).

## Recursion on data

Data that is defined recursively wants recursive code. A tree is empty, or a node with two trees. So its height is 0, or 1 + the larger height of the two. The same shape gives you size, sum, copying, comparing and printing. JSON, HTML, file systems and program syntax are all trees.

**Mutual recursion**: A calls B, and B calls A. Parsers do this: an expression contains terms, and a term may contain an expression in brackets.

## When subproblems repeat

The naive Fibonacci function, `fib(n-1) + fib(n-2)`, computes the same values again and again, exponentially often. Store each result the first time (**memoisation**), and it is linear. If subproblems *overlap*, you have left divide and conquer and entered dynamic programming, which has a chapter of its own.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Base case | Where the recursion stops |
| Call stack | The frames of active calls |
| Tail call | A call as the last action, which can become a jump |
| Memoisation | Storing results of calls (no "r": from "memo") |
| Backtracking | Try, undo, try the next |
| Pruning | Dropping branches that cannot succeed |
| Search tree | All sequences of choices, as a tree |

## Exercises

1. Write a recursive function that prints all subsets of an array.
2. What is wrong? `int f(int n) { if (n == 0) return 0; return 1 + f(n - 2); }`
3. Reverse a string recursively. Why is it a bad idea for long strings?
4. Write the 8 queens program without recursion.

<details><summary>Answers</summary>

1. For item i: recurse without it, then recurse with it. At i = n, print. That gives 2ⁿ leaves.
2. For odd n it jumps over 0 and goes on until the stack overflows. The base case has to catch everything: `n <= 0`.
3. Swap the ends and recurse on the middle. The depth is n/2, and a loop does the same in constant space.
4. The array `col` *is* the stack. Move a variable `row` up and down.

</details>

## Going deeper

- *Algorithms*, Jeff Erickson, the first two chapters.
- *The Little Schemer*, Friedman and Felleisen, which teaches recursion by questions and answers.
