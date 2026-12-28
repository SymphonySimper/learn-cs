# Arrays, lists, stacks and queues

A **data structure** is a way to arrange data so that certain operations are cheap. No structure is good at everything. Choosing one means knowing which operations you need most.

An **abstract data type** (ADT) says *what* the operations are ("a stack has push and pop"). A data structure is *how* it is done ("with an array"). Keep the two apart when you think.

## The two basic layouts

**Contiguous**: all items next to each other, as in arrays. **Linked**: each item knows where the next is.

| Operation | Array | Linked list |
|---|---|---|
| Get item i | O(1) | O(n) |
| Add at the end | O(1) amortised | O(1) with a tail pointer |
| Insert or delete in the middle | O(n), by shifting | O(1) *if you are already there* |
| Memory per item | only the item | plus one or two pointers and allocator overhead |
| Cache | excellent | poor |

The table makes lists look good for inserting. In practice, finding the place takes O(n) with a cache miss per step, while shifting an array moves 64 bytes per instruction or so. **Arrays win for nearly everything.** Bjarne Stroustrup, who made C++, likes to demonstrate this.

Linked lists are right in a few cases. The items may already be elsewhere in memory and belong to several lists at once (kernels do this). Or the items must not move. You also find them in free lists, LRU caches and lock-free structures.

## Dynamic array

The growing array from the C part is the default container of almost every language: `Vec`, `vector`, `ArrayList`, `list`, JavaScript arrays. If you know the size in advance, reserve it.

Two tricks:

- **Swap-remove**: to delete item i when the order does not matter, move the last item into its place. O(1).
- **Batch deletion**: walk with a read and a write index and copy what you keep. O(n) for any number of deletions.

## Stack

The last one in is the first one out (**LIFO**). The operations are `push` and `pop`. An array with a length is all you need.

Stacks appear whenever things are nested: function calls, undo, brackets, going back in a browser, parsing. Any recursion can be rewritten with an explicit stack.

```c
#include <stdio.h>

int balanced(const char *s) {
    char stack[256];
    int n = 0;
    for (; *s; s++) {
        switch (*s) {
        case '(': case '[': case '{':
            if (n == 256) return 0;
            stack[n++] = *s;
            break;
        case ')': if (!n || stack[--n] != '(') return 0; break;
        case ']': if (!n || stack[--n] != '[') return 0; break;
        case '}': if (!n || stack[--n] != '{') return 0; break;
        }
    }
    return n == 0;
}

int main(void) {
    printf("%d %d %d\n", balanced("f(a[i], {x})"), balanced("(]"), balanced("(("));
}
```

```output
1 0 0
```

## Queue

The first one in is the first one out (**FIFO**). A naive array queue would shift everything at each `dequeue`. The good way is a **ring buffer**, which you saw in the chapter on devices: two indices running round in a circle.

A **deque** ("deck") allows both at both ends. It is the most flexible, and a ring buffer that grows does it with O(1).

Queues sit between producers and consumers of different speed, and they drive breadth-first search.

## Techniques with sequences

These patterns solve a surprising share of all array problems.

**Two pointers.** One from each end, or one fast and one slow. The pair-sum function in the last chapter was one. Another: to find a cycle in a linked list, let one pointer move one step and another two. If there is a cycle, they meet (**Floyd's tortoise and hare**).

**Sliding window.** For questions about neighbouring runs: add an item on the right, and remove from the left while a rule is broken. Each item enters once and leaves once, so it is O(n), although it looks like two loops:

```c
#include <stdio.h>
#include <string.h>

/* Length of the longest piece without a repeated character. */
int longest_unique(const char *s) {
    int seen[256] = {0}, best = 0, left = 0;
    for (int right = 0; s[right]; right++) {
        seen[(unsigned char)s[right]]++;
        while (seen[(unsigned char)s[right]] > 1)
            seen[(unsigned char)s[left++]]--;
        if (right - left + 1 > best) best = right - left + 1;
    }
    return best;
}

int main(void) {
    printf("%d %d %d\n", longest_unique("abcabcbb"), longest_unique("aaaa"),
           longest_unique("sliding window"));
}
```

```output
3 1 7
```

**Prefix sums.** Store the running total: `p[i]` = sum of the first i items. Then the sum from l to r is `p[r] - p[l]`, in O(1), however long. In two dimensions, it gives the sum of any rectangle of an image from four lookups (**summed-area table**, used in games and vision).

**Monotonic stack.** Keep a stack whose values only rise or fall. It finds "the next larger item" for all positions in O(n).

## Gap buffers and ropes

How does a text editor insert a letter in the middle of a 10 MB file without moving megabytes?

- A **gap buffer** keeps a hole at the cursor. Typing fills it. Moving the cursor moves the hole. Emacs does this.
- A **rope** is a tree whose leaves are pieces of text. Insertions change only a path in the tree.
- A **piece table** never changes the original. It keeps a list of pieces that point into the original or into an append-only buffer of additions. Undo is easy. VS Code uses a variant.

## Skip list

A linked list with express lanes: each item is also in the next higher lane with probability ½. Searching starts in the top lane and drops down. All operations take O(log n) on average, without any rebalancing. Redis uses it for sorted sets, and LSM databases for their in-memory part, since it is easy to make concurrent.

## Jargon you can now read

| Term | Meaning |
|---|---|
| ADT | Abstract data type: the operations, without the implementation |
| LIFO, FIFO | Last in first out; first in first out |
| Contiguous | Without gaps in memory |
| Deque | A queue open at both ends |
| Ring buffer, circular buffer | A fixed array used in a circle |
| Sliding window | A run of neighbours that moves along |
| Prefix sum, scan | Running totals |
| Sentinel | A dummy item that removes special cases |

## Exercises

1. Build a queue from two stacks. What does an operation cost, amortised?
2. Design a stack that also returns its minimum in O(1).
3. Given stock prices by day, find the best single buy and later sell, in one pass.
4. Why does removing items from an array *while* iterating forwards skip some of them?

<details><summary>Answers</summary>

1. Push onto stack A. To dequeue, pop from B. If B is empty, first move everything from A to B, which reverses it. Each item is moved once, so O(1) amortised.
2. Keep a second stack with the minimum at each height.
3. Remember the lowest price so far. At each day, the candidate is price − lowest.
4. After removing item i, the next one slides into position i, and your loop goes on to i + 1. Go backwards, or use the read/write pattern.

</details>

## Going deeper

- *Algorithms*, Sedgewick and Wayne, with an excellent website and visualisations.
- "Text Editor: Data Structures", a blog post by Avery Laird, and the one on VS Code's piece tree.
