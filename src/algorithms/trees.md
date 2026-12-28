# Trees and balanced trees

If trees are new to you, begin with [step by step](trees-by-hand.md).

A hash table finds a key at once, but it knows nothing about order. When you ask for "all orders between March and May", or "the next free number", you need a structure that keeps things sorted *and* allows cheap changes. That is a search tree.

## Walking a tree

A **binary tree** node has a left and a right child. There are four usual ways to visit everything:

| Order | Visit | Use |
|---|---|---|
| Pre-order | node, left, right | copying, printing as an outline |
| In-order | left, node, right | sorted output from a search tree |
| Post-order | left, right, node | deleting, computing sizes: children first |
| Level order | row by row, with a queue | shortest depth |

## Binary search trees

The rule (invariant): everything in the left subtree is smaller than the node, and everything on the right is larger. Searching is binary search: go left or right at each node. The cost is the *height*.

If keys arrive in random order, the height is about 2 log n. If they arrive in sorted order, which is common, every node goes to the right, and the tree is a linked list with height n. So the tree must keep itself **balanced**.

## Rotations

The tool for balancing is a **rotation**. It changes the height and keeps the order:

```text
        y                     x
       / \    rotate right   / \
      x   C  ------------>  A   y
     / \                       / \
    A   B     <-----------    B   C
               rotate left
```

In both, the in-order sequence is A x B y C.

- **AVL trees** store heights and allow a difference of 1 between siblings. They are very flat, and good for reading.
- **Red–black trees** colour the nodes. No red node has a red child, and all paths from the root down have equally many black nodes. So the longest path is at most twice the shortest. Fewer rotations. Used in C++'s `std::map`, Java's `TreeMap`, and the Linux kernel.
- **Splay trees** move what was accessed to the root, so frequent things become fast.
- **Treaps** give each node a random priority and keep the tree a heap by priority. The result is as if the keys had come in random order: balanced with high probability. They are the easiest to write:

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct Node { int key; uint32_t prio; int size; struct Node *l, *r; } Node;

static uint32_t rng = 1;
uint32_t next(void) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng; }
int size(Node *n) { return n ? n->size : 0; }
int max(int a, int b) { return a > b ? a : b; }
int height(Node *n) { return n ? 1 + max(height(n->l), height(n->r)) : 0; }
Node *fix(Node *n) { n->size = 1 + size(n->l) + size(n->r); return n; }

Node *insert(Node *n, int key) {
    if (!n) {
        n = calloc(1, sizeof *n);
        if (!n) abort();
        n->key = key; n->prio = next();
        return fix(n);
    }
    if (key < n->key) {
        n->l = insert(n->l, key);
        if (n->l->prio > n->prio) {               /* rotate right */
            Node *x = n->l;
            n->l = x->r; x->r = fix(n);
            return fix(x);
        }
    } else if (key > n->key) {
        n->r = insert(n->r, key);
        if (n->r->prio > n->prio) {               /* rotate left */
            Node *x = n->r;
            n->r = x->l; x->l = fix(n);
            return fix(x);
        }
    }
    return fix(n);
}

int kth(Node *n, int k) {                         /* the k-th smallest, from 0 */
    int left = size(n->l);
    if (k < left) return kth(n->l, k);
    if (k == left) return n->key;
    return kth(n->r, k - left - 1);
}

int main(void) {
    Node *root = NULL;
    for (int i = 0; i < 100000; i++) root = insert(root, i);   /* sorted input! */
    printf("%d keys, height %d\n", size(root), height(root));
    printf("the 50000th is %d\n", kth(root, 50000));
}
```

```output
100000 keys, height 38
the 50000th is 50000
```

A plain search tree would have height 100,000 here. The ideal is 17. Note `size`: by storing one extra number per node (**augmenting** the tree), you can ask for ranks in O(log n). The same idea gives **interval trees** and much more.

## B-trees

Each step down a binary tree is a cache miss, or on a disk, a disk read. So use fewer, fatter nodes. A **B-tree** node holds many keys in sorted order, and one more child than keys:

```text
                 [ 30 | 60 ]
               /      |      \
     [10|20|25]   [35|40|50]   [70|80|90]
```

- All leaves are at the same depth.
- Each node is at least half full.
- Inserting into a full node **splits** it in two and pushes the middle key up. If the root splits, the tree grows by one level *at the top*. So it is always balanced.

With 4 KB nodes and 200 keys each, four levels hold over a billion keys. The top levels stay in memory, so a lookup takes one or two disk reads. All relational databases and many file systems rely on it. In the **B+ tree** variant, the values are only in the leaves, and the leaves are linked for quick range scans.

It is good in memory too, because a node fits a few cache lines. Rust's `BTreeMap` is one.

## Heaps, tries and others

- **Heap**: only the smallest item is easy to find. It comes in the next chapter.
- **Trie**: branches by letters of the key. See advanced structures.
- **Merkle tree**: each node stores the hash of its children, so the root's hash fingerprints everything, and two copies can find their differences quickly. Git, Bitcoin, and databases that compare replicas use it.
- **k-d tree, quadtree, BVH**: these are for finding things in space. See the chapter on geometry.
- **Syntax tree**: programs.

## Persistent trees

To "change" a tree without touching the old version, copy only the nodes on the path from the root to the change, and share the rest. That costs O(log n), and both versions stay usable. This is **structural sharing**. It is how functional languages have immutable collections, and it is the copy-on-write you know from file systems.

## Which one?

| Need | Take |
|---|---|
| Look up by key only | hash table |
| Order, ranges, minimum and maximum | balanced tree, B-tree |
| Built once, then only read | sorted array |
| Only the smallest item | heap |
| On a disk | B+ tree or LSM tree |

## Jargon you can now read

| Term | Meaning |
|---|---|
| BST | Binary search tree |
| Balanced | Height is O(log n) |
| Rotation | Local change that keeps the order |
| Fan-out | Children per node |
| Red–black, AVL, treap, splay | Ways to stay balanced |
| Page split | A full B-tree node divided in two |
| Order statistics | Finding the k-th item |
| Persistent data structure | Old versions stay usable (not "saved on disk") |
| Structural sharing | Versions share unchanged parts |

## Exercises

1. Write a function that checks whether a binary tree is a valid search tree. Why is comparing each node with its two children not enough?
2. Find the smallest key that is ≥ x.
3. How many levels does a B-tree with a fan-out of 500 need for 100 million keys?
4. Print a tree level by level.

<details><summary>Answers</summary>

1. A node deep on the left may still be larger than the root. Pass down an allowed range (low, high) and narrow it at each step.
2. Walk down from the root. When a key is ≥ x, remember it and go left. Otherwise go right. The last one remembered is the answer.
3. 500² = 250,000 and 500³ = 125 million, so three.
4. Use a queue: take a node out, print it, put its children in.

</details>

## Going deeper

- *Introduction to Algorithms*, the chapters on red–black trees and B-trees.
- "The Ubiquitous B-Tree", Douglas Comer, 1979. Short and still valid.
- *Purely Functional Data Structures*, Chris Okasaki.
