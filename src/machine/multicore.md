# Many cores: coherence and memory ordering

One core pretends to run your instructions in order. Several cores sharing memory cannot keep up that pretence towards each other. This chapter covers the two surprises, coherence and ordering. They are behind every "impossible" concurrency bug.

## Coherence: keeping the copies equal

Each core has its own L1 and L2. If cores A and B both have a copy of the same line and A writes to it, B's copy is out of date. A **cache coherence** protocol prevents this. The classic one, **MESI**, gives each line a state:

| State | Meaning |
|---|---|
| **M**odified | I have the only copy, and it is newer than memory |
| **E**xclusive | I have the only copy, equal to memory |
| **S**hared | Others may have it as well |
| **I**nvalid | Not usable |

The rule: **many readers or one writer.** Before writing, a core must tell all others to drop their copies. So a line written by several cores bounces between them, at 50 to 200 cycles per trip.

(You will meet "many readers or one writer" again as the borrowing rule of Rust, as read–write locks, and in distributed caches.)

## False sharing

Coherence works on lines, not variables. If two threads write to *different* variables in the same line, the line bounces although nothing is shared:

```c
#include <pthread.h>
#include <stdio.h>
#include <time.h>

enum { N = 50000000 };
struct { volatile long a; volatile long b; } close_by;
struct { volatile long a; char pad[128]; volatile long b; } apart;

void *count(void *p) {
    volatile long *c = p;
    for (int i = 0; i < N; i++) (*c)++;
    return NULL;
}

double race(volatile long *a, volatile long *b) {
    struct timespec s, e;
    pthread_t t1, t2;
    clock_gettime(CLOCK_MONOTONIC, &s);
    pthread_create(&t1, NULL, count, (void *)a);
    pthread_create(&t2, NULL, count, (void *)b);
    pthread_join(t1, NULL);
    pthread_join(t2, NULL);
    clock_gettime(CLOCK_MONOTONIC, &e);
    return (e.tv_sec - s.tv_sec) * 1e3 + (e.tv_nsec - s.tv_nsec) / 1e6;
}

int main(void) {
    printf("same line:      %.0f ms\n", race(&close_by.a, &close_by.b));
    printf("separate lines: %.0f ms\n", race(&apart.a, &apart.b));
}
```

```text,sample
same line:      50 ms
separate lines: 12 ms
```

This is "just false sharing, pad it to a cache line". You now know exactly what they meant.

## The lost update

`counter++` is three steps: load, add, store. Two cores can interleave them:

```text
core A: load 5
core B:            load 5
core A: store 6
core B:            store 6        two increments, and the result is 6
```

Coherence does not help, because each single access was fine. You need the three steps to be one indivisible, **atomic** operation. CPUs have instructions for it:

- **fetch-and-add**: add, and return the old value.
- **compare-and-swap** (CAS): "if the value is still X, make it Y, and tell me whether it worked". With CAS in a loop you can build any atomic update.

An uncontended atomic takes about 5 to 20 cycles, and much more if cores fight for the line. All locks are built on top of these.

## Ordering: the deeper surprise

Two threads, with x and y both 0 at the start:

```text
thread 1:   x = 1;  a = y;
thread 2:   y = 1;  b = x;
```

Can both a and b end up 0? Go through any interleaving, and you find that at least one write comes before both reads. So the answer should be no. But on real machines, x86 included: **yes**.

The reason is the **store buffer**. A core puts its writes into a private queue and goes on, without waiting for the cache. Its own reads see the queue, and other cores do not, for a moment. Compilers also reorder memory accesses, for the same reason: with one thread, nobody can tell.

The simple world of interleavings is called **sequential consistency**. What the hardware really promises is its **memory model**:

- **x86** is fairly strong (**TSO**, total store order): only a later read may overtake an earlier write.
- **ARM** and **RISC-V** are weak: nearly any two independent accesses may be reordered. Code with a hidden bug may work on your PC and fail on a phone.

## Acquire and release

You rarely want total order, which is expensive. Usually you want one thing: *publish some data, then raise a flag, and every thread that sees the flag must see the data.*

```c
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>

int message;                       /* ordinary data */
atomic_int ready = 0;

void *producer(void *arg) {
    message = 42;
    atomic_store_explicit(&ready, 1, memory_order_release);
    return NULL;
}

int main(void) {
    pthread_t t;
    pthread_create(&t, NULL, producer, NULL);
    while (!atomic_load_explicit(&ready, memory_order_acquire)) { /* spin */ }
    printf("%d\n", message);
    pthread_join(t, NULL);
}
```

```output
42
```

- A **release** store: nothing before it may move after it. "All of my work is done, here it is."
- An **acquire** load: nothing after it may move before it. "First look, then use."

If an acquire load reads the value from a release store, then everything before the store **happens before** everything after the load. Locks work the same: locking acquires, and unlocking releases.

Available orderings, from weak to strong:

| Ordering | Guarantee | Use |
|---|---|---|
| relaxed | atomic, but no order | counters for statistics |
| acquire / release | order between a pair | flags, queues, locks |
| seq_cst | one global order for all | the default, when unsure |

A **data race** is two threads accessing the same place without synchronisation, at least one of them writing. In C and C++, that is undefined behaviour. In safe Rust, it does not compile.

`volatile` in C is **not** for threads. It stops the compiler from removing accesses, which is needed for device registers, but it is neither atomic nor ordered. (In the false sharing demo it only keeps the loop from being optimised away.) In Java, `volatile` means something else: it *is* ordered.

## Scaling, and its limit

If a fraction p of a program can be parallelised over n cores, the speed-up is

\\[ S(n) = \frac{1}{(1-p) + p/n} \\]

This is **Amdahl's law**. With 95% parallel, 16 cores give a factor of 9, and infinitely many give only 20. The serial part wins. **Gustafson's law** is the cheerful answer: with more cores, people usually solve larger problems, in which the parallel part grows.

In practice, sharing hurts before Amdahl does. The best way to scale is **not to share**: give each core its own data, and combine at the end.

## Bigger machines

- **SMT** (Intel calls it Hyper-Threading): one core pretends to be two, so that one thread uses the units that the other leaves idle. It gives perhaps 20–30% more, not double.
- **NUMA** (non-uniform memory access): on servers with several chips, each has its own memory. Reaching the other's takes perhaps twice as long. Keep threads near their data.
- **Big and small cores**: phones and laptops mix fast cores with efficient ones.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Cache coherence, MESI | Keeping copies in different cores equal |
| False sharing | Unrelated variables in one cache line |
| Atomic | Indivisible as seen by others |
| CAS | Compare-and-swap |
| Memory model | What orders of memory accesses may be seen |
| Memory barrier, fence | An instruction that forbids reordering across it |
| Acquire / release | One-way barriers for publishing data |
| Happens-before | The order that a program can rely on |
| Contention | Several threads fighting for the same thing |
| NUMA | Memory that is nearer to some cores |
| Embarrassingly parallel | Splits into independent parts without effort |

## Exercises

1. Sixteen threads count events in one shared atomic counter. It is slow. Improve it.
2. What is wrong with `while (!done) {}`, where `done` is an ordinary `int` set by another thread?
3. A job is 90% parallel. What is the speed-up on 10 cores, and what would it be with endless cores?
4. Build `fetch_and_max` from compare-and-swap.

<details><summary>Answers</summary>

1. One counter per thread, each on its own cache line, added up when somebody reads the total.
2. It is a data race. The compiler may read `done` once and loop for ever. Even if it does read it, the data that `done` announces may not be visible yet.
3. 1 / (0.1 + 0.09) ≈ 5.3, and 10.
4. Load the old value. In a loop: if old ≥ new, stop. Otherwise CAS(old → new). If that fails, take the value it saw as the old one and repeat.

</details>

## Going deeper

- *Rust Atomics and Locks*, Mara Bos. Free online, and the clearest book on this, whatever your language.
- "Memory Barriers: a Hardware View for Software Hackers", Paul McKenney.
- Preshing on Programming (blog), the series on memory ordering.
