# Heaps and priority queues

A **priority queue** always hands you the most important item next. Schedulers, timers, shortest paths, event simulations and "top 10" lists need it. Sorting everything would do more than necessary, since you only ever want the front.

## The heap

A **binary heap** is a complete binary tree in which every parent is ≤ its children (a min-heap). Siblings have no order. So the smallest is at the root, and that is all you know.

"Complete" means that rows are filled from left to right without gaps. So it needs no pointers. Store it row by row in an array:

```text
          2                index:  0  1  2  3  4  5
        /   \              value:  2  5  3  9  6  8
       5     3
      / \   /              children of i:  2i + 1 and 2i + 2
     9   6 8               parent of i:    (i - 1) / 2
```

- **Push**: append at the end, and swap it upwards while it is smaller than its parent (**sift up**).
- **Pop**: take the root, move the last item to the top, and swap it downwards with its smaller child (**sift down**).

Both follow one path, so they take O(log n).

```c
#include <stdio.h>

typedef struct { int time; const char *what; } Event;
static Event heap[64];
static int n;

void push(Event e) {
    int i = n++;
    while (i > 0 && e.time < heap[(i - 1) / 2].time) {
        heap[i] = heap[(i - 1) / 2];            /* parent moves down */
        i = (i - 1) / 2;
    }
    heap[i] = e;
}

Event pop(void) {
    Event top = heap[0], last = heap[--n];
    int i = 0;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && heap[c + 1].time < heap[c].time) c++;
        if (last.time <= heap[c].time) break;
        heap[i] = heap[c];                      /* smaller child moves up */
        i = c;
    }
    heap[i] = last;
    return top;
}

int main(void) {
    push((Event){30, "send report"});
    push((Event){10, "retry request"});
    push((Event){20, "flush cache"});
    while (n) {
        Event e = pop();
        printf("t=%d: %s\n", e.time, e.what);
        if (e.time == 10) push((Event){15, "retry again"});   /* events make events */
    }
}
```

```output
t=10: retry request
t=15: retry again
t=20: flush cache
t=30: send report
```

This little program is a **discrete event simulation**: jump from event to event instead of ticking through time. Network simulators and operating system timers do the same.

## Building one from an array

Pushing n items costs O(n log n). It goes faster if you sift *down* from the middle to the front: O(n). Half of the nodes are leaves and do nothing, a quarter move at most one step, an eighth at most two, and that sum stays below 2n.

**Heapsort**: build a max-heap, then swap the root to the end repeatedly. n log n guaranteed, and in place. It jumps around in memory and is therefore slower than quicksort in practice.

## Top k

To find the 10 largest of a billion numbers, keep a **min**-heap of size 10. If a new number is larger than the smallest in the heap, replace the root. O(n log k) time, 10 items of memory, and it works on a stream. (Yes, a *min*-heap for the *largest*: the root is the one to be thrown out next.)

## Merging k sorted lists

Keep the front of each list in a heap. Take the smallest and refill from its list. This takes O(n log k). External sorting and LSM databases merge their files this way.

## Median of a stream

A max-heap for the smaller half and a min-heap for the larger, kept equal in size. The median is at the two roots.

## Changing priorities

Dijkstra's algorithm wants to lower the priority of an item in the middle. You would have to know where it is, so keep a table from item to position (**indexed heap**). The lazy way is usually as fast: push a new entry, and ignore outdated ones when they come out.

## Variants

- **d-ary heap** with 4 or 8 children: flatter, and children share a cache line. This is often faster in practice.
- **Fibonacci heap**: decrease-key in O(1) amortised. Important in theory, too complicated in practice.
- **Pairing heap**: this is simple, and fast in practice.
- **Timing wheel**: for many timers with limited precision, an array of slots like the face of a clock. Inserting is O(1). Kernels and network libraries use it for millions of timeouts, most of which are cancelled before they fire.

(The "heap" from which `malloc` takes memory has nothing to do with this one.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| Priority queue | The abstract type: take out the most important |
| Heap | The usual implementation |
| Min-heap, max-heap | Smallest or largest at the root |
| Sift up, sift down, heapify | Restoring the order |
| Top-k | The k best items |
| k-way merge | Merging many sorted sequences |
| Timing wheel | An array of slots for timers |

## Exercises

1. Is a sorted array a valid min-heap? Is every heap sorted?
2. Where in a min-heap can the *largest* item be?
3. You must send 1 million scheduled e-mails at their times. New ones keep coming, and some are cancelled. Design it.
4. How do you use a heap to give a fair turn to tasks with different weights?

<details><summary>Answers</summary>

1. Yes, and no.
2. In any of the leaves, which are the second half of the array.
3. A heap by time. Sleep until the root is due, or until a new earlier one arrives. Mark cancelled ones in a set and skip them. (In production, store them in a database with an index on the time, so that they survive a crash.)
4. Order by virtual runtime: used time / weight. This is what Linux did, with a tree.

</details>

## Going deeper

- *Algorithms*, Sedgewick and Wayne, chapter 2.4.
- "Hashed and Hierarchical Timing Wheels", Varghese and Lauck (paper).
