# Sorting, step by step

This chapter is slow on purpose. It takes five small numbers and moves them by hand, until you can see each algorithm before you read its code. The [next chapter](sorting.md) then goes fast. If you've never been comfortable with algorithms, this is the place to begin.

**How to use it**: take a pen and write the numbers on slips of paper. Before each output, *predict* the next line. If you only read, it will feel clear and be gone tomorrow.

## The problem

We have `5 2 4 1 3` and want `1 2 3 4 5`. You see the answer at once. A program can't: it may only do two things, **compare** two items and **swap** two items. A sorting algorithm is a plan for which ones to compare next.

## Selection sort: find the smallest, put it in front

What would you do with cards on a table? Look for the smallest and put it on the left. Then the smallest of the rest, and so on.

```text
5 2 4 1 3      smallest is 1: swap it with the first
1 2 4 5 3      from position 2 on, smallest is 2: already there
1 2 4 5 3      from position 3 on, smallest is 3: swap with the 4
1 2 3 5 4      from position 4 on, smallest is 4: swap with the 5
1 2 3 4 5      done
```

In code, "for each position" is one loop, and "look for the smallest of the rest" is another loop inside it.

## Insertion sort: keep the left side sorted

You're dealt one card at a time, and push it into the right place in your hand.

```text
5 | 2 4 1 3    the 5 alone is sorted
2 5 | 4 1 3    2 goes before 5
2 4 5 | 1 3    4 goes between
1 2 4 5 | 3    1 goes all the way to the front
1 2 3 4 5 |
```

The bar is the important part. **Everything to the left of the bar is always sorted.** A sentence like this, true after every round, is called an **invariant**. If you can say it, you understand the algorithm, and you can write the code without learning it by heart.

Here are both, printing what they do:

```c
#include <stdio.h>

int steps;
void show(const int *a, int n) { for (int i = 0; i < n; i++) printf("%d ", a[i]); printf("\n"); }

void selection_sort(int *a, int n) {
    for (int i = 0; i < n - 1; i++) {
        int smallest = i;                          /* position, not value */
        for (int j = i + 1; j < n; j++) {
            steps++;
            if (a[j] < a[smallest]) smallest = j;
        }
        int t = a[i]; a[i] = a[smallest]; a[smallest] = t;
        show(a, n);
    }
}

void insertion_sort(int *a, int n) {
    for (int i = 1; i < n; i++) {
        int card = a[i], j = i;
        while (j > 0 && (steps++, a[j - 1] > card)) {
            a[j] = a[j - 1];                       /* move the larger one to the right */
            j--;
        }
        a[j] = card;                               /* the gap is here */
        show(a, n);
    }
}

int main(void) {
    int a[] = {5, 2, 4, 1, 3}, b[] = {5, 2, 4, 1, 3}, c[] = {1, 2, 3, 4, 5};
    steps = 0; printf("selection:\n"); selection_sort(a, 5); printf("%d comparisons\n", steps);
    steps = 0; printf("insertion:\n"); insertion_sort(b, 5); printf("%d comparisons\n", steps);
    steps = 0; printf("insertion, already sorted:\n"); insertion_sort(c, 5); printf("%d comparisons\n", steps);
}
```

```output
selection:
1 2 4 5 3 
1 2 4 5 3 
1 2 3 5 4 
1 2 3 4 5 
10 comparisons
insertion:
2 5 4 1 3 
2 4 5 1 3 
1 2 4 5 3 
1 2 3 4 5 
9 comparisons
insertion, already sorted:
1 2 3 4 5 
1 2 3 4 5 
1 2 3 4 5 
1 2 3 4 5 
4 comparisons
```

(There's also **bubble sort**: walk through again and again, swapping neighbours in the wrong order. It's famous because it's easy to explain, and worse than insertion sort at everything.)

## How slow is that?

With 5 cards, selection sort compares 4 + 3 + 2 + 1 = 10 times. With n cards, about n²/2.

| n | comparisons | at 100 million per second |
|---|---|---|
| 1,000 | 500 thousand | nothing |
| 100,000 | 5 billion | 50 seconds |
| 10,000,000 | 50 trillion | almost 6 days |

Ten times as many items, a hundred times the work. That's what **O(n²)** means, and why people looked for something better.

## Merge sort: two sorted piles are easy

Now comes a new idea. Suppose you already had two *sorted* piles: `2 5` and `1 3 4`. Joining them is easy: look only at the two top cards, take the smaller one, repeat.

```text
2 5     1 3 4      take 1
2 5     3 4        take 2
5       3 4        take 3
5       4          take 4
5                  take 5          → 1 2 3 4 5
```

Five cards, about five steps. You never have to search.

And where do the two sorted piles come from? Cut the pile in half and sort each half *in the same way*. Until a pile has only one card, because one card is always sorted.

```text
        5 2 4 1 3
       /         \            cut
    5 2           4 1 3
   /   \         /     \
  5     2       4      1 3
                      /   \
                     1     3
  ----------------------------    now upwards: merge
    2 5           4    1 3
                   \  /
    2 5           1 3 4
       \         /
        1 2 3 4 5
```

```c
#include <stdio.h>

void merge_sort(int *a, int n, int depth) {
    if (n <= 1) return;                            /* one card is sorted */
    int middle = n / 2;
    merge_sort(a, middle, depth + 1);              /* trust it: the left half is now sorted */
    merge_sort(a + middle, n - middle, depth + 1); /* and the right half */

    int out[16], left = 0, right = middle;         /* 16 is enough for this small example */
    for (int k = 0; k < n; k++) {
        if (right == n || (left < middle && a[left] <= a[right])) out[k] = a[left++];
        else out[k] = a[right++];
    }
    for (int k = 0; k < n; k++) a[k] = out[k];

    printf("%*smerged:", depth * 4, "");
    for (int k = 0; k < n; k++) printf(" %d", a[k]);
    printf("\n");
}

int main(void) {
    int a[] = {5, 2, 4, 1, 3};
    merge_sort(a, 5, 0);
}
```

```output
    merged: 2 5
        merged: 1 3
    merged: 1 3 4
merged: 1 2 3 4 5
```

The recursion looks like magic the first time. Don't follow it down. Say: "*if* both halves come back sorted, then my merging makes the whole sorted." That's all you have to check ([recursion](recursion.md)).

**How fast?** Each level merges all n cards once, which takes n steps. There are as many levels as you can halve n: about 10 for 1000 cards, and about 20 for a million. So the total is n × log n. For 10 million items that's about 230 million steps instead of 50 trillion: *two seconds instead of six days*.

## Quicksort: sort by "smaller" and "larger"

The other way round: first divide *cleverly*, and then there's nothing to merge.

Take any card, say 3, as the **pivot**. Smaller ones to the left, larger ones to the right:

```text
5 2 4 1 3     pivot 3
2 1 | 3 | 5 4       the 3 is now in its final place
```

Then do the same with `2 1` and with `5 4`. Finished: `1 2 3 4 5`.

If the pivot is about in the middle, there are again log n levels. If it's always the smallest, only one card is removed each time, and we're back at n². That's why it's chosen at random. The code is in the [next chapter](sorting.md).

## Binary search: what sorting gives you

I'm thinking of a number from 1 to 100. You ask "50?", I say "higher", you ask "75?". Each question throws half away. Seven questions are always enough.

It works on every *sorted* array:

```c
#include <stdio.h>

int find(const int *a, int n, int x) {
    int low = 0, high = n - 1;                     /* if x is there, it lies in low..high */
    while (low <= high) {
        int middle = low + (high - low) / 2;
        printf("  look at position %d: %d", middle, a[middle]);
        if (a[middle] == x) { printf(", found\n"); return middle; }
        if (a[middle] < x) { printf(", too small\n"); low = middle + 1; }
        else { printf(", too large\n"); high = middle - 1; }
    }
    printf("  nothing left\n");
    return -1;
}

int main(void) {
    int a[] = {2, 5, 8, 12, 16, 23, 38, 56, 72, 91};
    printf("23:\n"); find(a, 10, 23);
    printf("6:\n"); find(a, 10, 6);
}
```

```output
23:
  look at position 4: 16, too small
  look at position 7: 56, too large
  look at position 5: 23, found
6:
  look at position 4: 16, too large
  look at position 1: 5, too small
  look at position 2: 8, too large
  nothing left
```

Among a *billion* sorted items, 30 looks are enough. The classic mistakes: writing `low = middle` (then it can run for ever), or using it on unsorted data.

## In real life

You call the library's sort. In interviews and competitions too, unless the question is about sorting itself. What matters is knowing *that sorting costs n log n* and *what becomes easy afterwards*: binary search, duplicates side by side, merging intervals.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Invariant | A sentence that's true after every round |
| Selection, insertion, bubble sort | Three simple ones, O(n²) |
| Merge | Joining two sorted lists by comparing their fronts |
| Pivot | The item by which quicksort divides |
| Trace, dry run | Playing the program through on paper |
| Binary search | Halving a sorted range again and again |

## Exercises

Do these on paper first.

1. Sort `4 3 2 1` with insertion sort. How many comparisons? Why is this the worst case?
2. Merge `1 4 6` and `2 3 9`. Write down each step.
3. Do quicksort on `7 1 6 2 5`, always taking the last item as the pivot.
4. Close the page and write selection sort from memory. If you get stuck, say the plan in words first.
5. Change `find` so that it returns where a missing number *would* have to be inserted.

<details><summary>Answers</summary>

1. 1 + 2 + 3 = 6. Every card has to pass all those before it.
2. 1, 2, 3, 4, 6, 9. When one pile is empty, take the rest of the other.
3. Pivot 5: `1 2 | 5 | 7 6`. Left, pivot 2: `1 | 2`. Right, pivot 6: `6 | 7`. Result `1 2 5 6 7`.
5. Return `low` at the end. It's the first position whose item isn't smaller.

</details>

## Going deeper

- visualgo.net: see each algorithm move, with your own numbers.
- *Grokking Algorithms*, Aditya Bhargava. Drawn, gentle, the best first book.
