# Trees and B-trees, step by step

A sorted array is quick to search but slow to insert into: everything behind the new item has to move. A list is quick to insert into but slow to search. A **tree** is the attempt to have both. We build one by hand, watch it go wrong, and then repair it in the way databases do.

## A tree of questions

Insert the numbers `5 2 8 1 3 9`, one after another. The rule: **smaller goes left, larger goes right**, until there's a free place.

```text
5            5            5            5              5              5
            /            / \          / \            / \            / \
           2            2   8        2   8          2   8          2   8
                                    /              / \            / \   \
                                   1              1   3          1   3   9
```

This is a **binary search tree** (BST). The top node is the **root**, those below a node are its **children**, and one without children is a **leaf**.

Searching for 3: it is smaller than 5, so go left. It is larger than 2, so go right. There it is, after 3 looks. Each step throws away a whole half, as in [binary search](sorting-by-hand.md).

Now walk through it by this rule: *first everything on the left, then the node itself, then everything on the right*. On paper, you get 1 2 3 5 8 9. **Sorted**, all by itself. This is called an **in-order** walk.

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct Node { int key; struct Node *left, *right; } Node;

Node *insert(Node *n, int key) {
    if (!n) {                                         /* a free place: here it goes */
        n = calloc(1, sizeof *n);
        if (!n) abort();
        n->key = key;
    } else if (key < n->key) n->left = insert(n->left, key);
    else if (key > n->key) n->right = insert(n->right, key);
    return n;
}
int find(Node *n, int key) {                          /* returns the number of looks */
    int looks = 0;
    while (n) { looks++; if (n->key == key) break; n = key < n->key ? n->left : n->right; }
    return looks;
}
void walk(Node *n) { if (n) { walk(n->left); printf("%d ", n->key); walk(n->right); } }
int height(Node *n) {
    if (!n) return 0;
    int l = height(n->left), r = height(n->right);
    return 1 + (l > r ? l : r);
}

int main(void) {
    int mixed[] = {5, 2, 8, 1, 3, 9}, sorted[] = {1, 2, 3, 5, 8, 9};
    Node *a = NULL, *b = NULL;
    for (int i = 0; i < 6; i++) { a = insert(a, mixed[i]); b = insert(b, sorted[i]); }
    printf("walk: "); walk(a); printf("\n");
    printf("mixed order:  height %d, 9 found after %d looks\n", height(a), find(a, 9));
    printf("sorted order: height %d, 9 found after %d looks\n", height(b), find(b, 9));
}
```

```output
walk: 1 2 3 5 8 9 
mixed order:  height 3, 9 found after 3 looks
sorted order: height 6, 9 found after 6 looks
```

## How it goes wrong

The last line is the problem. If the data arrive *already sorted*, each one goes to the right of the last:

```text
1
 \
  2
   \
    3
     \
      5 …
```

This isn't a tree any more, but a list. With a million items, a million looks instead of 20. And sorted data aren't rare: numbers of invoices, dates, names from a list.

There are two repairs. One is to **rotate** nodes when one side gets too heavy ([next chapter](trees.md)). The other is to change what a node *is*.

## The B-tree: nodes with room

Let a node hold *several* keys, and grow **upwards** rather than downwards.

Our rule for this small example: at most 2 keys per node. If a third comes in, the node **splits**: the middle key moves up to the parent, and the other two become separate nodes.

Insert 1, 2, 3, 4, 5, 6, 7: sorted, the worst case from above.

```text
insert 1, 2      [1 2]

insert 3         [1 2 3]  too full!   the 2 goes up:

                    [2]
                   /   \
                 [1]   [3]

insert 4            [2]
                   /   \
                 [1]   [3 4]

insert 5         [3 4 5] too full, the 4 goes up:

                    [2 4]
                   /  |  \
                 [1] [3] [5]

insert 6, 7      [5 6 7] too full, the 6 goes up: [2 4 6] too full as well! The 4 goes up:

                       [4]
                     /     \
                  [2]       [6]
                 /   \     /   \
               [1]   [3] [5]   [7]
```

Look at the last picture: perfectly balanced, although the data came sorted. **All leaves are always at the same depth**, because the tree only gets higher if the *root* splits, and then everywhere at once.

Searching works as before. At a node with the keys `2 4`, there are now three questions: is it smaller than 2, between 2 and 4, or larger than 4?

```c
#include <stdio.h>
#include <stdlib.h>

enum { MAX = 2 };                                      /* keys per node; real ones have hundreds */
typedef struct Node { int n, key[MAX + 1]; struct Node *kid[MAX + 2]; } Node;   /* one spare place */

Node *new_node(void) { Node *x = calloc(1, sizeof *x); if (!x) abort(); return x; }

void split(Node *parent, int i) {                      /* kid i is too full: its middle key goes up */
    Node *left = parent->kid[i], *right = new_node();
    int middle = left->n / 2;
    for (int k = middle + 1; k < left->n; k++) right->key[right->n++] = left->key[k];
    for (int k = middle + 1; k <= left->n; k++) right->kid[k - middle - 1] = left->kid[k];
    left->n = middle;
    for (int k = parent->n; k > i; k--) { parent->key[k] = parent->key[k - 1]; parent->kid[k + 1] = parent->kid[k]; }
    parent->key[i] = left->key[middle];
    parent->kid[i + 1] = right;
    parent->n++;
}
void put(Node *x, int key) {
    int i = x->n;
    if (!x->kid[0]) {                                  /* a leaf: sort it in */
        for (; i > 0 && x->key[i - 1] > key; i--) x->key[i] = x->key[i - 1];
        x->key[i] = key; x->n++;
        return;
    }
    while (i > 0 && x->key[i - 1] > key) i--;          /* which child is responsible? */
    put(x->kid[i], key);
    if (x->kid[i]->n > MAX) split(x, i);
}
Node *insert(Node *root, int key) {
    put(root, key);
    if (root->n > MAX) {                               /* the only place where the tree grows */
        Node *top = new_node();
        top->kid[0] = root;
        split(top, 0);
        return top;
    }
    return root;
}
void show(Node *x) {
    printf("(");
    for (int i = 0; i <= x->n; i++) {
        if (x->kid[0]) show(x->kid[i]);
        if (i < x->n) printf(i + 1 < x->n && !x->kid[0] ? "%d " : "%d", x->key[i]);
    }
    printf(")");
}

int main(void) {
    Node *root = new_node();
    for (int key = 1; key <= 7; key++) { root = insert(root, key); printf("+%d  ", key); show(root); printf("\n"); }
    for (int key = 8; key <= 1000000; key++) root = insert(root, key);
    int height = 1;
    for (Node *x = root; x->kid[0]; x = x->kid[0]) height++;
    printf("a million sorted keys: %d levels\n", height);
}
```

```output
+1  (1)
+2  (1 2)
+3  ((1)2(3))
+4  ((1)2(3 4))
+5  ((1)2(3)4(5))
+6  ((1)2(3)4(5 6))
+7  (((1)2(3))4((5)6(7)))
a million sorted keys: 19 levels
```

(The brackets are nodes. `((1)2(3))` means: 2 on top, 1 on the left, 3 on the right.)

## Why databases love it

Each step down the tree means reading a node from the disk. That's slow, but it hardly matters whether you read 10 bytes or 8000 (one **page**). So make the nodes as large as a page: hundreds of keys, hundreds of children.

| Children per node | Levels for 100 million keys |
|---|---|
| 2 | 27 |
| 10 | 8 |
| 400 | 4 |

Four reads instead of 27, and the top levels are in memory anyway. When you write `CREATE INDEX` in SQL, you get exactly this. In most databases it's a **B+ tree**: the values are only in the leaves, and each leaf points to the next, so "all from 10 to 50" means finding the 10 and walking on ([storage engines](../databases/storage-engines.md)).

By the way: the B in B-tree does *not* stand for "binary". Its inventors never said what it stands for.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Root, leaf, child, parent | Top; without children; below; above |
| BST | Binary search tree: smaller left, larger right |
| Height, depth | Number of levels; distance from the root |
| In-order | Left, node, right: gives the sorted order |
| Balanced | All branches about equally long |
| Degenerate | Has become a list |
| B-tree, B+ tree | Many keys per node; values only in linked leaves |
| Split, fan-out | Dividing a full node; number of children |

## Exercises

On paper:

1. Insert `4 2 6 1 3 5 7` into a BST. What's the height? Which order of the same numbers gives the largest height?
2. Continue the B-tree from the text with 8, 9 and 10.
3. How do you find the smallest key in a BST? And in a B-tree?
4. Why must *deleting* be more complicated than inserting? What do you do with a node that has two children?

<details><summary>Answers</summary>

1. Height 3, perfectly balanced. Sorted, forwards or backwards, gives 7.
2. 8: `[7 8]`. 9: `[7 8 9]` → 8 goes up, `[6 8]`. 10: `[9 10]`.
3. Always go to the left, or to the first child.
4. The gap has to be filled. In a BST, find the next larger key. It is the leftmost one in the right subtree. Put it in place of the deleted one. Then delete it from its old place, where it has at most one child.

</details>

## Going deeper

- visualgo.net/en/bst, and "B-Tree Visualization" by David Galles (University of San Francisco): insert your own numbers.
- "B-trees and database indexes", Ben Dicken (PlanetScale blog), with animations.
