# Memory management in the kernel

The machine part showed how virtual memory works in hardware. Here is the other side: how the kernel decides who gets which page, and what it does when there are not enough.

## Handing out physical pages

The kernel keeps a record for each physical frame: free, used by a process, holding file data, or its own.

To get several neighbouring frames, Linux uses the **buddy allocator**. Free memory is kept in blocks of 1, 2, 4, 8 … pages. If you need 2 and only an 8 is free, it is split into 4 + 4, and one 4 into 2 + 2. Two halves of the same split are **buddies**. When both are free again, they merge. The buddy's address differs in exactly one bit, so it is found at once.

For its own small objects, the kernel uses **slabs** on top of this: a page full of equal slots for one type.

## The page cache

When you read a file, the kernel keeps its pages in memory in case someone wants them again. When you write, it changes the cached page, marks it dirty, and writes it out later (**write-back**, after some seconds, or when too much is dirty).

So the first read of a file may take a second, and the next one a few milliseconds. When you benchmark, be clear which you are measuring.

Unused memory is wasted memory. A healthy Linux system shows little "free" and much "available".

## When memory runs out: which page has to go?

The best choice is known: evict the page that will not be used for the longest time (**Bélády's algorithm**). It needs to know the future, so it only serves as a yardstick.

- **FIFO**: evict the page that has been there longest. This is simple and bad. It even has the property that *more* memory can cause *more* faults (Bélády's anomaly).
- **LRU**: evict what has not been used for the longest time. Good in practice, but recording the time of each access would be far too expensive.
- **Clock**: this is an approximation of LRU. Pages lie in a circle. The hardware sets a "used" bit at each access. The hand goes round: if the bit is set, clear it and move on (a second chance). If it is not set, evict.

```c
#include <stdio.h>
#include <string.h>

enum { FRAMES = 3 };

int clock_faults(const int *refs, int n) {
    int page[FRAMES], used[FRAMES] = {0}, hand = 0, faults = 0;
    memset(page, -1, sizeof page);
    for (int i = 0; i < n; i++) {
        int hit = 0;
        for (int f = 0; f < FRAMES; f++)
            if (page[f] == refs[i]) { used[f] = 1; hit = 1; }
        if (hit) continue;
        faults++;
        while (used[hand]) { used[hand] = 0; hand = (hand + 1) % FRAMES; }
        page[hand] = refs[i];
        used[hand] = 1;
        hand = (hand + 1) % FRAMES;
    }
    return faults;
}

int main(void) {
    int friendly[] = {1, 2, 1, 3, 1, 4, 1, 5, 1, 2};
    int loop[] = {1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4};
    printf("one hot page: %d faults of 10\n", clock_faults(friendly, 10));
    printf("loop over 4 pages, 3 frames: %d faults of 12\n", clock_faults(loop, 12));
}
```

```output
one hot page: 7 faults of 10
loop over 4 pages, 3 frames: 12 faults of 12
```

The second result is LRU's famous weakness. If you go in circles over slightly more than fits, it always evicts exactly what you need next, and *every* access misses. One big scan can also flush everything useful out of a cache.

So better policies separate "seen once" from "seen often". Linux has an active and an inactive list. Databases use LRU-K or 2Q. Newer ones have names such as ARC, TinyLFU and S3-FIFO. The same problem and the same solutions turn up in CPU caches, databases, web caches and your own code.

## Swap and thrashing

Pages without a file behind them (heap, stack) can only be evicted by writing them to **swap**. If the total of all working sets exceeds memory, each process continually evicts the pages of others. The CPU is idle, the disk is busy, and nothing moves: **thrashing**. The only cures are fewer processes or more memory.

A middle way is **compressed memory** (zram, zswap, and the default on macOS and Android): pages are compressed and kept in memory, which is much faster than a disk.

## The OOM killer

Linux promises more memory than it has (overcommit), because most programs never use all they ask for. If it cannot keep its promises, the **OOM killer** chooses a victim, mainly by size, and kills it. Your database is the largest process? Then it is the victim. The kernel log (`dmesg`) says so. `oom_score_adj` changes the odds.

In a container with a memory limit, the same happens within the group: exit code 137.

## Useful calls

- `mmap` maps files or empty memory. `munmap` gives it back.
- `madvise` gives hints: "I will read in sequence", "I do not need this any more".
- `mlock` forbids swapping out. For keys, and for real-time audio.
- `mprotect` changes permissions. JIT compilers write code and then make it executable.

**mmap or read?** Mapping a file avoids a copy, and lets you treat it as an array. But errors arrive as signals (`SIGBUS`) instead of return values, you have no control over when it is read or written. And a page fault blocks the thread at an unexpected place. Database authors argue about it regularly, and most serious databases manage their own buffers.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Buddy allocator | Splits and merges blocks of powers of two |
| Page cache | File contents kept in memory |
| Dirty page | Changed, but not yet written to disk |
| LRU, clock, ARC | Policies for what to evict |
| Working set | What is really in use at the moment |
| Thrashing | More time spent paging than working |
| Overcommit | Promising more memory than exists |
| Scan resistance | A cache that survives one big scan |

## Exercises

1. Why does copying a large file sometimes seem to finish at once, and then removing the USB stick takes a minute?
2. In the loop example, which policy would do better than LRU? How many faults would the optimal one have?
3. `free -h` shows 200 MB free of 32 GB, and 20 GB available. Is that a problem?
4. Build an LRU cache with `get` and `put` in constant time. Which two data structures do you combine?

<details><summary>Answers</summary>

1. The copy went into the page cache. Unmounting has to write out the dirty pages.
2. MRU (most recently used), of all things. The optimum has 6 faults: 1, 2, 3, then 4 replaces 3, then 3 replaces 2, then 2 replaces 1. Check it by hand.
3. No. Most of it is page cache.
4. A hash table for finding, and a doubly linked list for the order. Each access moves the entry to the front, and evictions take from the back.

</details>

## Going deeper

- *Understanding the Linux Virtual Memory Manager*, Mel Gorman. Free online.
- "FIFO queues are all you need for cache eviction" (the S3-FIFO paper).
- "Are You Sure You Want to Use MMAP in Your Database Management System?" (paper and video).
