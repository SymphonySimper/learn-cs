# Sorting and searching

If sorting is new to you, begin with [sorting, step by step](sorting-by-hand.md).

You will hardly ever write a sort for production, since libraries have excellent ones. We study it because it is the ideal laboratory: one simple problem, and nearly every idea of algorithm design.

## Insertion sort: O(n²), and still useful

Like sorting cards in your hand: take the next, and shift it left into its place. For almost sorted data it is nearly linear, and for up to about 20 items nothing is faster. That is why the big algorithms use it for small pieces.

## Merge sort: O(n log n), always

Sort both halves, then merge two sorted runs by repeatedly taking the smaller front item.

- Guaranteed n log n.
- **Stable**: equal items keep their order.
- Reads sequentially, so it works for data larger than memory (**external sorting**): sort pieces that fit, write them to disk, and merge them all. Databases do this.
- Needs O(n) extra space.

## Quicksort: usually the fastest

Choose a **pivot**. Move smaller items left and larger ones right (**partition**). Recurse on both sides. Nothing needs combining.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void insertion_sort(int *a, int n) {
    for (int i = 1; i < n; i++) {
        int x = a[i], j = i;
        for (; j > 0 && a[j - 1] > x; j--) a[j] = a[j - 1];
        a[j] = x;
    }
}

void quicksort(int *a, int n) {
    while (n > 16) {
        int pivot = a[rand() % n];          /* random: no input is always bad */
        int i = 0, j = n - 1;
        while (i <= j) {                    /* Hoare's partition */
            while (a[i] < pivot) i++;
            while (a[j] > pivot) j--;
            if (i <= j) { int t = a[i]; a[i++] = a[j]; a[j--] = t; }
        }
        /* recurse into the smaller side, loop on the larger: depth <= log n */
        if (j + 1 < n - i) { quicksort(a, j + 1); a += i; n -= i; }
        else { quicksort(a + i, n - i); n = j + 1; }
    }
    insertion_sort(a, n);
}

void merge_sort(int *a, int *tmp, int n) {
    if (n <= 16) { insertion_sort(a, n); return; }
    int m = n / 2, i = 0, j = m, k = 0;
    merge_sort(a, tmp, m);
    merge_sort(a + m, tmp, n - m);
    while (i < m && j < n) tmp[k++] = a[j] < a[i] ? a[j++] : a[i++];
    while (i < m) tmp[k++] = a[i++];
    while (j < n) tmp[k++] = a[j++];
    memcpy(a, tmp, n * sizeof *a);
}

int main(void) {
    enum { N = 100000 };
    static int a[N], b[N], tmp[N];
    for (int i = 0; i < N; i++) a[i] = b[i] = rand() % 1000;
    quicksort(a, N);
    merge_sort(b, tmp, N);
    int sorted = 1;
    for (int i = 1; i < N; i++) sorted &= a[i - 1] <= a[i];
    printf("sorted: %d, both agree: %d\n", sorted, memcmp(a, b, sizeof a) == 0);
}
```

```output
sorted: 1, both agree: 1
```

It works in place and is kind to caches. Its weakness: if the pivot is always the smallest item, it needs n² steps. "Take the first item as pivot" fails on input that is already sorted, of all things. A random pivot makes the bad case extremely unlikely for every input.

**Introsort** (C++'s `std::sort`) starts as quicksort and switches to heapsort if the recursion gets too deep. **Pattern-defeating quicksort** is a refinement, which Rust's unstable sort was based on.

**Timsort** (Python, Java for objects) is a merge sort that looks for runs which are already sorted. Real data often has them.

## What to look for

| | Worst | Extra space | Stable |
|---|---|---|---|
| Insertion | n² | 1 | yes |
| Merge | n log n | n | yes |
| Quick | n² (very rare) | log n | no |
| Heap | n log n | 1 | no |
| Counting, radix | n + range | n | yes |

**Stability** matters when you sort by several keys. Sort by name, then stably by department, and within each department the names are still in order.

## Faster than n log n

The bound applies only to sorting by comparisons. If keys are small integers, you can count:

- **Counting sort**: count how often each value occurs. This takes O(n + range).
- **Radix sort**: sort by the last digit, then stably by the one before, and so on. For 32-bit numbers with a digit of 8 bits, 4 passes are enough. For large arrays of integers it is often the fastest of all. GPUs use it.
- **Bucket sort**: distribute into ranges, and sort each.

## Searching

**Linear search**: O(n), and the best for a few dozen items or unsorted data.

**Binary search**: O(log n) on sorted data. You saw it with its invariant in the logic chapter. Remember the version "find the first position where the condition is true". It works for much more than arrays: any question that goes from no to yes exactly once can be answered by bisection. *What is the smallest server size that handles the load? Which commit broke it? What is the largest font that still fits?* This is called **binary search on the answer**.

**Interpolation search** guesses the position from the value, as you do with a phone book.

## Selection: the k-th smallest

To find the median, you need not sort. **Quickselect**: partition as in quicksort, then continue only in the side that contains position k. This takes n + n/2 + n/4 + … = O(n) on average. `nth_element` in C++ and `select_nth_unstable` in Rust do this.

For the **top k** out of a stream too large to keep, use a heap of size k ([heaps](heaps.md)).

## Sort first, think later

Sorting is a tool for other problems. Once data is sorted, duplicates are neighbours, the closest pair of numbers is adjacent, two lists can be intersected in one pass, and overlapping intervals can be merged from left to right. When you are stuck, ask: "would it help if this were sorted?"

## Comparators

A comparison function must be consistent: if a < b and b < c, then a < c. The popular `return a - b` overflows for large values of opposite sign. JavaScript's `sort()` without an argument compares as *text*, so 10 comes before 9. And NaN breaks any order.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Stable sort | Equal items keep their order |
| Pivot, partition | The dividing value; splitting by it |
| Comparison sort | One that only asks "which is smaller?" |
| External sort | For data that does not fit in memory |
| Introsort, Timsort, pdqsort | The hybrids inside real libraries |
| Quickselect | Finding the k-th item without sorting |
| Lexicographic | Ordered like words in a dictionary |

## Exercises

1. In the merge step, why does `a[j] < a[i] ? a[j] : a[i]` give a stable sort, and `<=` not?
2. You have 1 TB of data and 16 GB of memory. How do you sort it?
3. Given meetings as (start, end), find the largest number that take place at the same time.
4. A sorted array was rotated, for example 5 6 7 1 2 3. Find a value in O(log n).

<details><summary>Answers</summary>

1. With equal items, `<` takes the one from the left half first, which keeps the order.
2. Read 16 GB at a time, sort, and write out about 64 runs. Then merge them all in one pass, with a heap over the 64 fronts and a buffer of some MB for each.
3. Make events (+1 at the start, −1 at the end), sort them by time, and keep a running total. The maximum is the answer. This is a **sweep line**.
4. Compare the middle with the ends: at least one half is properly sorted. Check whether the value is in it. Otherwise it is in the other half.

</details>

## Going deeper

- *The Art of Computer Programming*, volume 3, Donald Knuth. Everything there is.
- *Programming Pearls*, Jon Bentley.
- Toptal's or VisuAlgo's sorting animations.
