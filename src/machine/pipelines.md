# Pipelines, prediction and out-of-order execution

The simple loop of fetch, decode and execute would complete one instruction every few cycles. Your CPU completes up to about six *per* cycle. This chapter explains how, and which kinds of code can use it.

## The pipeline

Washing, drying and folding laundry take an hour each. Four loads one after another: 12 hours. But when the first load moves to the dryer, the washer is free. Overlap them: 6 hours. Each load still takes three hours (latency), but one finishes every hour (throughput).

A CPU does the same with instructions:

```text
cycle:          1   2   3   4   5   6   7
instruction 1   F   D   X   M   W
instruction 2       F   D   X   M   W
instruction 3           F   D   X   M   W
```

Fetch, Decode, eXecute, Memory, Write back. The clock only has to be long enough for the slowest *stage*. Modern pipelines have 10 to 20 stages.

## Hazards

Overlap creates three kinds of trouble:

- **Data hazard.** Instruction 2 needs the result of instruction 1, which has not been written yet. **Forwarding** passes it on directly from the ALU's output. If the result is still on its way from memory, the pipeline must wait: a **stall**, or bubble.
- **Structural hazard.** Two instructions need the same unit.
- **Control hazard.** After a conditional jump, which instruction comes next? The answer is known only many stages later.

## Branch prediction

Waiting after each jump would be terrible, since about every sixth instruction is one. So the CPU **guesses** and carries on (**speculative execution**). If it was right, nothing was lost. If it was wrong, it throws the work away and starts again: a **misprediction** costs about 15 to 20 cycles.

The guesses are very good, well above 95% for typical code, because most branches are boring: loops go round again, errors do not happen. Predictors keep a history of each branch and even recognise patterns.

They fail when the outcome is truly random. Here is the famous demonstration, summing only the large values of an array:

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

enum { N = 1 << 16 };
static int data[N];

int cmp(const void *a, const void *b) { return *(int *)a - *(int *)b; }

double measure(void) {
    struct timespec s, e;
    long keep = 0;
    clock_gettime(CLOCK_MONOTONIC, &s);
    for (int round = 0; round < 200; round++) {
        long sum = 0;
        for (int i = 0; i < N; i++)
            if (data[i] >= 128) {
                sum += data[i];
                __asm__ volatile("" : "+r"(sum));  /* keep the branch */
            }
        keep += sum;
    }
    __asm__ volatile("" : : "r"(keep));              /* pretend to use it */
    clock_gettime(CLOCK_MONOTONIC, &e);
    return ((e.tv_sec - s.tv_sec) * 1e9 + e.tv_nsec - s.tv_nsec) / (200.0 * N);
}

int main(void) {
    for (int i = 0; i < N; i++) data[i] = rand() % 256;
    printf("random order: %.2f ns per element\n", measure());
    qsort(data, N, sizeof *data, cmp);
    printf("sorted:       %.2f ns per element\n", measure());
}
```

```text,sample
random order: 1.70 ns per element
sorted:       0.74 ns per element
```

The same instructions and the same data, only in another order. When sorted, the branch is "no, no, no, … yes, yes, yes", and easy to predict.

The first `__asm__` line stops the compiler from removing the branch. Normally it would replace such an `if` by a **conditional move** or vector instructions, which compute both possibilities and choose. That is **branchless** code: slightly more work, but no guessing. It wins if the branch is unpredictable, and can lose if it is predictable.

## Superscalar and out-of-order

Why should a CPU complete only one instruction per cycle? A **superscalar** CPU has several ALUs and load units, and fetches 4 to 10 instructions per cycle. But neighbours often depend on each other:

```text
a = load x      ; may take 200 cycles, if x is not in a cache
b = a + 1       ; has to wait
c = d * e       ; does not depend on a
```

An **out-of-order** CPU lets `c` go ahead. Instructions wait in a window (the **reorder buffer**, some hundreds of entries) and start as soon as their inputs are ready. They **retire**, meaning that their effects become official, in the original order. So to your program it looks as if everything ran in sequence.

**Register renaming** removes false conflicts. If two unrelated computations both use `rax`, each gets its own physical register. A chip with 16 named registers has hundreds inside.

So what limits speed is the **dependency chain**. Summing an array with one accumulator forces each addition to wait for the last. For floating point, with a latency of about 4 cycles, that means one element per 4 cycles, no matter how many adders are idle. Break the chain and it flies:

```c
#include <stdio.h>
#include <time.h>

enum { N = 4096 };
static double a[N];

double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

int main(void) {
    for (int i = 0; i < N; i++) a[i] = i;
    int rounds = 20000;

    double t = now(), s = 0;
    for (int r = 0; r < rounds; r++)
        for (int i = 0; i < N; i++) s += a[i];
    double one = (now() - t) / ((double)rounds * N);

    t = now();
    double s0 = 0, s1 = 0, s2 = 0, s3 = 0;
    for (int r = 0; r < rounds; r++)
        for (int i = 0; i < N; i += 4) {
            s0 += a[i]; s1 += a[i + 1]; s2 += a[i + 2]; s3 += a[i + 3];
        }
    double four = (now() - t) / ((double)rounds * N);

    printf("one chain:   %.2f ns per element (sum %g)\n", one, s);
    printf("four chains: %.2f ns per element (sum %g)\n", four, s0 + s1 + s2 + s3);
}
```

```text,sample
one chain:   3.11 ns per element (sum 1.67731e+11)
four chains: 0.79 ns per element (sum 1.67731e+11)
```

The compiler may not do this by itself, because floating point addition is not associative and the result could change. Now you know why `-ffast-math` makes some programs much faster.

## When speculation leaks

A wrong guess is undone: registers are restored, and stores are dropped. But one trace remains. Data loaded during the wrong guess is now **in the cache**, and that can be measured with a clock.

This is **Spectre**, published in 2018. An attacker trains the predictor to guess "in bounds", then passes an index that is out of bounds. The CPU speculatively reads a secret and uses it to choose which cache line to load. The attacker then times which line is fast. **Meltdown** did something similar across the boundary between user and kernel mode.

No rule of the instruction set was broken. The abstraction "wrong guesses have no effect" leaked through time. Such leaks are called **side channels**. The fixes cost performance, and the topic is still alive.

## What to do in your own code

1. First pick the right algorithm. None of this rescues a quadratic loop.
2. Measure: `perf stat ./program` shows IPC and branch misses.
3. In hot loops, make branches predictable or remove them. Group data by type before processing.
4. Avoid long chains in which each step needs the last one. Following pointers through a linked list is the worst case.
5. Leave cold code alone. Clear code matters more there.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Pipeline stall, bubble | A stage with nothing to do |
| Branch misprediction | A wrong guess, and the work thrown away |
| Speculative execution | Working ahead on a guess |
| Out-of-order (OoO) | Running instructions when ready, not in program order |
| Reorder buffer | The window of instructions in flight |
| Superscalar | More than one instruction per cycle |
| ILP | Instruction-level parallelism |
| Branchless | Written without unpredictable jumps |
| Frontend / backend bound | Limited by fetching and decoding / by execution and memory |
| Side channel | Leaking information through time, power or caches |

## Exercises

1. A loop has 10 instructions, one of which is a branch that is mispredicted 10% of the time at a cost of 20 cycles. The CPU otherwise runs 4 instructions per cycle. How much time goes to mispredictions?
2. Write a branchless `max` for ints in C, using only operators.
3. Why does a linked list profit so little from a wide out-of-order CPU?
4. A password check compares character by character and returns at the first difference. What is the side channel?

<details><summary>Answers</summary>

1. 2.5 cycles of work plus 2 cycles on average for mispredictions, so 44%.
2. `b ^ ((a ^ b) & -(a > b))`. In practice write `a > b ? a : b` and let the compiler do it.
3. The address of the next node is only known when the current one has been loaded. It is one long dependency chain through memory.
4. The time reveals how many characters were right, so the password can be guessed one character at a time. Use a **constant-time** comparison.

</details>

## Going deeper

- *Computer Architecture: A Quantitative Approach*, Hennessy and Patterson.
- "Modern Microprocessors: A 90-Minute Guide!", Jason Patterson (website).
- *Performance Analysis and Tuning on Modern CPUs*, Denis Bakhvalov. Free online.
