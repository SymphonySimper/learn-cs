# The memory hierarchy and caches

If you remember one thing from the machine part, let it be this: **memory is slow, and caches hide it, as long as your program behaves.** For most programs, the layout of data matters more than the number of instructions.

## The gap

A CPU core can do several operations in a quarter of a nanosecond. Fetching a number from main memory takes about 80 ns, in which it could have done over a thousand. Large memory is slow and fast memory is small, for physical reasons, so machines use a hierarchy:

| Level | Typical size | Latency | Shared by |
|---|---|---|---|
| Registers | 1 KB | 0 | one core |
| L1 cache | 32–128 KB | 1 ns (4–5 cycles) | one core |
| L2 cache | 0.5–4 MB | 4 ns | one core, or a few |
| L3 cache | 8–100+ MB | 10–20 ns | many cores |
| Main memory | GBs | 80–100 ns | all |

It works because of **locality**:

- **Temporal**: what you used, you will probably use again soon.
- **Spatial**: what is next to it, you will probably use as well.

## Cache lines

Caches do not hold single bytes. They work with **cache lines** of 64 bytes (128 on Apple chips). Ask for one byte and the whole line comes. If the next thing you need is in the same line, it is free.

The CPU also watches for patterns. If you walk through memory in order, the **prefetcher** loads the next lines before you ask.

So reading an array in order is nearly as fast as the hardware allows, and jumping around at random is nearly as slow as possible:

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

int main(void) {
    /* Follow a random cycle through arrays of growing size. Each step
       depends on the last, so this measures pure latency. */
    for (size_t kb = 16; kb <= 262144; kb *= 4) {
        size_t n = kb * 1024 / 64;
        struct { size_t next; char pad[56]; } *a = malloc(n * 64);
        for (size_t i = 0; i < n; i++) a[i].next = i;
        for (size_t i = n - 1; i > 0; i--) {     /* Sattolo: one big cycle */
            size_t j = (size_t)rand() % i, t = a[i].next;
            a[i].next = a[j].next;
            a[j].next = t;
        }
        size_t p = 0, steps = 5000000;
        for (size_t i = 0; i < n; i++) p = a[p].next;      /* warm up */
        double t = now();
        for (size_t i = 0; i < steps; i++) p = a[p].next;
        t = now() - t;
        printf("%7zu KB: %6.1f ns per access%s\n", kb, t / steps, p == n ? "!" : "");
        free(a);
    }
}
```

```text,sample
     16 KB:    1.3 ns per access
     64 KB:    4.0 ns per access
    256 KB:    5.8 ns per access
   1024 KB:   14.2 ns per access
   4096 KB:  119.6 ns per access
  16384 KB:  132.2 ns per access
  65536 KB:  144.0 ns per access
 262144 KB:  159.6 ns per access
```

This ran on a laptop CPU with 32 KB of L1 and 1 MB of L2 per core. You can see both edges: past 32 KB the time triples, and past 1 MB it jumps again. Real machines are less tidy than the table above. The 16 MB of L3 hardly show in this run, and every number is higher than in the table. Run it on your own machine and compare it with what `lscpu` says.

These few lines explain more performance mysteries than anything else in this book.

## Rows and columns

A 2D array in C is stored row by row (**row-major**). Walk along the rows and you use all 64 bytes of each line. Walk down the columns and you use 8 bytes of each and throw the rest away:

```c
#include <stdio.h>
#include <time.h>

enum { N = 4000 };
static double m[N][N];

double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}

int main(void) {
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) m[i][j] = i ^ j;
    double s = 0, t = now();
    for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) s += m[i][j];
    double rows = now() - t;
    t = now();
    for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) s += m[i][j];
    printf("rows %.0f ms, columns %.0f ms (%g)\n", rows, now() - t, s);
}
```

```text,sample
rows 36 ms, columns 60 ms (6.54833e+10)
```

Both loops are \\( O(n^2) \\) and do the same additions. Big O does not see this difference.

## How a cache finds things

When the CPU wants an address, the cache must answer at once. So a line cannot be stored just anywhere. The middle bits of the address choose a **set**, and each set has room for a few lines (**ways**), typically 8 to 16. The upper bits (the **tag**) are compared with all of them.

```text
address:  [      tag       |  set index  | offset in line ]
                                 6 bits        6 bits          (32 KB, 8-way L1)
```

- **Direct mapped**: one way. Simple, but two hot addresses may keep throwing each other out.
- **Fully associative**: a line may go anywhere. This is flexible, but expensive.
- **Set associative**: the compromise that everyone uses.

If a set is full, one line is thrown out (**eviction**), usually one that has not been used for a while (approximately **LRU**, least recently used).

Kinds of misses: **compulsory** (first use), **capacity** (your data does not fit), and **conflict** (it would fit, but too many lines share one set). The last kind appears when you step through memory in powers of two: a 4096 × 4096 matrix can be mysteriously slower than 4100 × 4100.

**Writes** usually go only to the cache at first, and the line is marked **dirty**. Memory is updated when the line is evicted (**write-back**).

## Writing cache-friendly code

**Prefer arrays to linked structures.** A linked list may touch a new line for each element. An array of 4-byte ints gets 16 elements per line, plus prefetching. For small sizes, a linear scan through an array beats a clever tree.

**Keep hot data together.** Suppose that you update the positions of a million game objects:

```c
struct Object { float x, y, z; char name[64]; int health; /* ... 200 bytes */ };
struct Object objects[1000000];           /* array of structs: AoS */

struct Objects {                          /* struct of arrays: SoA */
    float x[1000000], y[1000000], z[1000000];
    int health[1000000];
};
```

With the first layout, each update loads 3 or 4 lines to use 12 bytes. With the second, every byte loaded is used. This choice, **AoS versus SoA**, comes up again in games, databases (row stores and column stores) and GPUs. Thinking this way first is called **data-oriented design**.

**Mind the padding.** The compiler aligns fields, so that `struct { char a; double b; char c; }` takes 24 bytes. Order fields from large to small, and it takes 16.

**Work in blocks.** To multiply large matrices, cut them into tiles that fit into the cache and finish one tile after another (**blocking**, or tiling). It does the same arithmetic and can be many times faster.

**Shrink your data.** Using 4-byte indices instead of 8-byte pointers doubles how much fits.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Cache hit, miss | The data was there, or not |
| Cache line | 64 bytes, the unit of transfer |
| Working set | The data that a program is using at present |
| Locality | Using the same or neighbouring data again |
| Prefetching | Loading ahead of time |
| Eviction, LRU | Throwing out a line, by least recent use |
| Associativity | How many places a line may go |
| AoS, SoA | Array of structs, struct of arrays |
| Pointer chasing | Following links from node to node |
| Thrashing | Constantly evicting what you need next |
| Cache-oblivious | An algorithm that uses any cache well without knowing its size |

## Exercises

1. How many cache lines do you touch when you read one `int` field from each of 1000 structs of 100 bytes? And when those ints are in their own array?
2. Hash tables are \\( O(1) \\) and sorted arrays \\( O(\log n) \\). Why can the array win for 30 elements?
3. Why does the random walk above get slower beyond the L3 size, even past 100 ns?
4. You process an image column by column, because the algorithm needs it. What can you do?

<details><summary>Answers</summary>

1. About 1000, against 63.
2. All 30 fit in two or so cache lines, comparisons are cheap, and no hash has to be computed. Big O hides the constants.
3. The CPU must also translate addresses, and those translations have a cache of their own (the TLB), which misses too. That is the next chapter.
4. Transpose the image first (in blocks), work on rows, and transpose it back. Or process a strip of 16 columns at a time, so that you use each line fully.

</details>

## Going deeper

- "What Every Programmer Should Know About Memory", Ulrich Drepper. Long, and worth it.
- "Data-Oriented Design and C++", a talk by Mike Acton.
- *Computer Systems: A Programmer's Perspective*, chapter 6.
