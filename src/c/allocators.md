# The stack, the heap and allocators

`malloc` is not magic, and not a system call. It is ordinary library code that manages a big piece of memory. In this chapter you write one. Afterwards, terms such as fragmentation, arena and free list will be obvious.

## Three places for data

| | Stack | Heap | Static |
|---|---|---|---|
| Lifetime | until the function returns | until freed | the whole run |
| Size | fixed when compiled, a few MB in total | anything | fixed when compiled |
| Cost of allocating | moving one register | 20–100 ns, sometimes much more | none |
| Typical errors | overflow by deep recursion | leaks, use after free | hidden shared state |

A Linux main thread has 8 MB of stack by default. A **stack overflow** happens when recursion never ends, or when you put a huge array on it. The page below the stack is unmapped (**guard page**), so you crash instead of overwriting something.

## What an allocator must do

It gets large pieces from the kernel with `mmap` or `sbrk`, and hands out small ones. Requests come in any size and any order. It should be fast, waste little, and return addresses that are properly **aligned** (multiples of 16).

`free(p)` gets no size. So the allocator keeps a **header** just in front of each block:

```text
 | size, free? | your bytes ......... | size, free? | your bytes ... |
               ^ malloc returns this
```

If you write one byte beyond your block, you damage the next header, and the program crashes much later, inside some innocent `malloc`. This is why heap corruption is so confusing.

## A small malloc

```c
#include <stdio.h>
#include <stddef.h>
#include <string.h>

typedef struct Block {
    size_t size;               /* of the part behind the header */
    struct Block *next;        /* in order of address */
    int free;
    char pad[8];               /* keeps the header a multiple of 16 */
} Block;

_Alignas(16) static char heap[4096];
static Block *first;

void *my_malloc(size_t n) {
    if (!first) {
        first = (Block *)heap;
        *first = (Block){.size = sizeof heap - sizeof(Block), .free = 1};
    }
    n = (n + 15) & ~(size_t)15;                    /* round up to 16 */
    for (Block *b = first; b; b = b->next) {       /* first fit */
        if (!b->free || b->size < n) continue;
        if (b->size >= n + sizeof(Block) + 16) {   /* split the rest off */
            Block *rest = (Block *)((char *)(b + 1) + n);
            *rest = (Block){.size = b->size - n - sizeof(Block),
                            .next = b->next, .free = 1};
            b->size = n;
            b->next = rest;
        }
        b->free = 0;
        return b + 1;
    }
    return NULL;
}

void my_free(void *p) {
    if (!p) return;
    ((Block *)p - 1)->free = 1;
    for (Block *b = first; b; b = b->next)         /* merge neighbours */
        while (b->free && b->next && b->next->free) {
            b->size += sizeof(Block) + b->next->size;
            b->next = b->next->next;
        }
}

void show(const char *what) {
    printf("%-14s", what);
    for (Block *b = first; b; b = b->next)
        printf(" [%s %zu]", b->free ? "free" : "used", b->size);
    printf("\n");
}

int main(void) {
    char *a = my_malloc(100), *b = my_malloc(200), *c = my_malloc(50);
    show("a, b, c");
    my_free(b);
    show("free b");
    char *d = my_malloc(40);
    show("d goes in b's");
    my_free(a); my_free(c); my_free(d);
    show("free all");
}
```

```output
a, b, c        [used 112] [used 208] [used 64] [free 3584]
free b         [used 112] [free 208] [used 64] [free 3584]
d goes in b's  [used 112] [used 48] [free 128] [used 64] [free 3584]
free all       [free 4064]
```

Two ideas do the work: **splitting** a block that is too large, and **coalescing** neighbours that are free.

## Fragmentation

- **Internal**: waste inside a block, because sizes are rounded up.
- **External**: enough memory is free, but in pieces that are too small.

If you allocate a million small objects and free every second one, half the memory is free and no large request fits. Objects cannot be moved to close the gaps, because pointers to them may be anywhere. (Garbage collectors that know all pointers *can* move them.)

This is also why a long-running server may not shrink after a peak: one live object keeps a whole region from being returned.

## How real allocators are fast

Our search through all blocks is linear. Real ones (glibc's ptmalloc, **jemalloc**, **tcmalloc**, **mimalloc**) use:

- **Size classes.** Requests are rounded to one of about a hundred sizes, each with its own **free list**. Allocating means taking the first item off a list. A freed block stores the link inside itself, so the list costs nothing.
- **Slabs.** One page is divided into equal slots, so no headers are needed.
- **Thread caches.** Each thread has its own lists, so most calls take no lock. If one thread allocates and another frees, the blocks must find their way back, and this is the hard part.
- **Large requests** go directly to `mmap`.

Swapping the allocator is a cheap experiment that sometimes makes a multithreaded server noticeably faster.

## Do not allocate

The fastest allocation is none. Techniques, in order of usefulness:

**Reuse a buffer.** Clear it and fill it again, instead of making a new one in each round of a loop.

An **arena** is also called a region or a bump allocator. Take a large block. Allocating moves a pointer forward. You never free single items. You throw away everything at once:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct { char *base; size_t used, cap; } Arena;

void *arena_alloc(Arena *a, size_t n) {
    n = (n + 15) & ~(size_t)15;
    if (a->cap - a->used < n) return NULL;
    void *p = a->base + a->used;
    a->used += n;
    return p;
}

int main(void) {
    Arena a = {malloc(1 << 20), 0, 1 << 20};
    if (!a.base) return 1;
    for (int request = 0; request < 3; request++) {
        for (int i = 0; i < 1000; i++) arena_alloc(&a, 24);
        printf("request %d used %zu bytes\n", request, a.used);
        a.used = 0;                      /* frees 1000 objects at once */
    }
    free(a.base);
}
```

```output
request 0 used 32000 bytes
request 1 used 32000 bytes
request 2 used 32000 bytes
```

It fits whenever many objects share one lifetime: everything for one web request, one frame of a game, one file being compiled. It also makes leaks nearly impossible.

**Pool.** A fixed number of equal slots with a free list. Games keep bullets and particles like this.

**Indices instead of pointers.** Store all nodes in one array and refer to them by index. Indices are smaller, survive when the array moves, and keep the data close together.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Free list | A list of blocks ready for reuse |
| First fit, best fit | Take the first block that is big enough, or the smallest one |
| Coalescing | Merging free neighbours |
| Fragmentation | Free memory in useless pieces |
| Size class | A standard size to which requests are rounded |
| Arena, bump allocator | Move a pointer to allocate, free all at once |
| Slab, pool | Equal slots, reused |
| Allocation pressure | So many allocations that they cost noticeable time |
| Guard page | An unmapped page that catches overflows |

## Exercises

1. Our `my_free` walks over the entire heap. How could it find both neighbours at once?
2. Why is `free` in a real-time audio callback forbidden?
3. Write `my_realloc`. In which case can it avoid copying?
4. A server's memory rises for days. How do you tell a leak from fragmentation?

<details><summary>Answers</summary>

1. The next block starts at `p + size`. For the previous one, store the size at the *end* of each free block too (**boundary tags**), so you can step backwards.
2. It may take a lock or call the kernel, so its duration has no upper limit. The audio would stutter.
3. If the block is already large enough, or the next block is free and big enough to merge.
4. Compare the bytes that the program believes it holds (the allocator's statistics) with the RSS. If the first grows, it is a leak. If only the second grows, it is fragmentation.

</details>

## Going deeper

- "Untangling Lifetimes: The Arena Allocator", Ryan Fleury (blog).
- The mimalloc paper, *Free List Sharding in Action*.
- *Computer Systems: A Programmer's Perspective*, chapter 9, and its malloc lab.
