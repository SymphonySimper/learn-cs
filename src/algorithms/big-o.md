# Measuring algorithms: Big O

An **algorithm** is a precise recipe that solves a problem in a finite number of steps. Many recipes solve the same problem, and the difference between a good and a bad one can be the difference between a millisecond and the age of the universe. We need a way to compare them that does not depend on the machine.

If algorithms have always been your weak spot, you're in the right place. The chapters called "step by step" work through everything by hand first. And [problem patterns and a practice path](practice.md) says in what order to read this part and what to practise.

## Counting steps as the input grows

Do not measure seconds. Ask: **if the input doubles, what happens to the work?**

```c
for (int i = 0; i < n; i++)              // n rounds
    if (a[i] == x) return i;

for (int i = 0; i < n; i++)              // n * n rounds
    for (int j = 0; j < n; j++)
        if (i != j && a[i] == a[j]) return 1;
```

Suppose the exact count for some program is \\( 3n^2 + 50n + 200 \\). For n = 10,000 the terms are 300 million, 500 thousand and 200. Only the first matters. The factor 3 depends on the compiler and the CPU. So drop everything but the fastest-growing term and its factor: \\( O(n^2) \\).

**Definition.** \\( f(n) \\) is \\( O(g(n)) \\) if there are constants c and \\( n_0 \\) so that \\( f(n) \le c \cdot g(n) \\) for all \\( n \ge n_0 \\). In words: beyond some size, f is at most a constant multiple of g.

| Notation | Meaning | Like |
|---|---|---|
| \\( O(g) \\) | grows at most as fast | ≤ |
| \\( \Omega(g) \\) | at least as fast | ≥ |
| \\( \Theta(g) \\) | equally fast | = |

Strictly, a linear algorithm is also \\( O(n^2) \\), because O is an upper bound. In conversation, people say O and mean Θ.

## The usual classes

| Class | Name | Typical source | n you can handle in a second |
|---|---|---|---|
| \\( O(1) \\) | constant | array index, hash lookup | any |
| \\( O(\log n) \\) | logarithmic | halving | any |
| \\( O(n) \\) | linear | one pass | 10⁸–10⁹ |
| \\( O(n \log n) \\) | | sorting | 10⁷ |
| \\( O(n^2) \\) | quadratic | all pairs | 10⁴–10⁵ |
| \\( O(n^3) \\) | cubic | simple matrix product | 500–1000 |
| \\( O(2^n) \\) | exponential | all subsets | 25–30 |
| \\( O(n!) \\) | factorial | all orders | 11–12 |

Read the table backwards too. If a problem has n = 100,000, you need \\( n \log n \\) or better.

## How to analyse code

- One after another: add, and keep the larger.
- Nested: multiply.
- A loop in which i doubles or halves: \\( \log n \\).
- An inner loop from i to n: \\( n + (n-1) + \dots = n^2/2 \\), still quadratic.
- **A call inside a loop costs what the function costs.** `for … { if (list_contains(l, x)) … }` is quadratic. This hidden loop is the most common performance bug in ordinary code.
- Two inputs need two letters: \\( O(n \cdot m) \\), \\( O(V + E) \\).

## Recursion: the master theorem

Merge sort splits into 2 halves and does n work to combine: \\( T(n) = 2T(n/2) + n \\). Draw the tree of calls:

```text
level 0:           n                    work n
level 1:      n/2     n/2               work n
level 2:   n/4 n/4  n/4 n/4             work n
  ...                                   log n levels, so n log n
```

In general, for \\( T(n) = a\\,T(n/b) + n^d \\), compare the growth of the number of calls with the shrinking of the work, by looking at \\( \log_b a \\):

- if \\( d < \log_b a \\): the leaves dominate, \\( n^{\log_b a} \\);
- if equal: all levels cost the same, \\( n^d \log n \\);
- if \\( d > \log_b a \\): the root dominates, \\( n^d \\).

| Recurrence | Result | Example |
|---|---|---|
| T(n/2) + 1 | log n | binary search |
| 2T(n/2) + n | n log n | merge sort |
| 2T(n/2) + 1 | n | visiting a tree |
| T(n/2) + n | n | quickselect, with luck |
| 3T(n/2) + n | n^1.58 | Karatsuba multiplication |
| T(n−1) + n | n² | quicksort at its worst |
| 2T(n−1) + 1 | 2ⁿ | towers of Hanoi |

## Worst, average, amortised

- **Worst case**: this is a guarantee. It is important if somebody else chooses the input: attackers do exactly that.
- **Average case**: over random inputs. Is your input random?
- **Expected**: over random choices that the *algorithm* makes. This holds for every input.
- **Amortised**: averaged over a sequence of operations. Appending to a growing array costs n once in a while, when it is copied. But n appends copy at most 2n items in total, so each costs O(1) amortised. A single append can still be slow, which matters for real time.

## Space

Memory counts too. Recursion uses the stack, so a depth of n is O(n) space. **In-place** means O(1) extra. You can often trade: a table makes a program faster and larger (**time–space trade-off**).

## What Big O does not tell you

1. **Constants.** 100n is worse than n² up to n = 100. This is why libraries switch to simple insertion sort for small pieces.
2. **Memory access.** In theory, walking through an array and through a linked list are both O(n). In practice they differ by a factor of 10 or more.
3. **Your n.** If n is always 20, take the simplest code.

```c
#include <stdio.h>
#include <time.h>

/* Two ways to count pairs that sum to a target, in a sorted array. */
long slow(const int *a, int n, int target) {
    long c = 0;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) c += a[i] + a[j] == target;
    return c;
}
long fast(const int *a, int n, int target) {
    long c = 0;
    for (int i = 0, j = n - 1; i < j;) {
        int s = a[i] + a[j];
        if (s == target) c++;
        if (s <= target) i++; else j--;
    }
    return c;
}

int main(void) {
    static int a[80000];
    for (int i = 0; i < 80000; i++) a[i] = i;
    for (int n = 20000; n <= 80000; n *= 2) {
        clock_t t0 = clock();
        long x = slow(a, n, n);
        clock_t t1 = clock();
        long y = fast(a, n, n);
        clock_t t2 = clock();
        printf("n=%5d  n^2: %7.1f ms   n: %6.3f ms   %s\n", n,
               (t1 - t0) * 1e3 / CLOCKS_PER_SEC, (t2 - t1) * 1e3 / CLOCKS_PER_SEC,
               x == y ? "same answer" : "BUG");
    }
}
```

```text,sample
n=20000  n^2:   127.7 ms   n:  0.011 ms   same answer
n=40000  n^2:   533.4 ms   n:  0.036 ms   same answer
n=80000  n^2:  1955.5 ms   n:  0.082 ms   same answer
```

Double n: the first time quadruples, and the second doubles. You can find the class of any program in this way.

## Lower bounds

Sometimes you can prove that nobody can do better. To find the largest of n unsorted numbers you must look at all of them. Sorting by comparisons needs at least \\( n \log_2 n \\) of them, roughly: there are n! possible orders, each comparison halves the candidates at best, and \\( \log_2 n! \approx n \log_2 n \\). So merge sort is optimal in this sense. (Sorting *without* comparisons can beat it.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| Asymptotic | As n goes to infinity |
| Linear, quadratic, … | O(n), O(n²) |
| Amortised | Averaged over a sequence |
| Accidentally quadratic | A hidden loop inside a loop |
| In-place | With constant extra memory |
| Pathological, adversarial input | The worst case, perhaps on purpose |
| Tractable | Solvable in reasonable (polynomial) time |
| "Constant factors matter" | A reminder that O hides them |

## Exercises

1. What is the complexity? `for (i = n; i > 0; i /= 2) for (j = 0; j < i; j++) work();`
2. Building a string of n characters with `s = s + c` in a loop, where strings are immutable: what does that cost?
3. A web page makes a database query for each of the n items it shows. What is that problem called? Is it a matter of Big O?
4. Algorithm A takes n² ns, and B takes 1000 · n · log₂ n ns. From which n on is B faster?

<details><summary>Answers</summary>

1. n + n/2 + n/4 + … < 2n, so O(n).
2. Each step copies everything so far: 1 + 2 + … + n, so O(n²). Use a buffer or a string builder.
3. The **N+1 query problem**. Both are linear, but n round trips to the database cost far more than one query with n rows. It is a matter of constants, very large ones.
4. When n = 1000 · log₂ n, which is about n = 13,700.

</details>

## Going deeper

- *Introduction to Algorithms*, Cormen, Leiserson, Rivest and Stein ("CLRS"). The reference for this part.
- *Algorithms*, Jeff Erickson. Free, and the best written.
- "Accidentally Quadratic" (blog), a collection of real cases.
