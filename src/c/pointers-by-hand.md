# Pointers, box by box

Pointers are where most people give up on C. Yet there's only *one* idea: **a box can hold the address of another box.** All the rest is practice in keeping apart "the box" and "what the box points to". So we draw every step.

## Every box has an address

Memory is one long street of bytes, numbered from the start. A variable is a house on it. Its **address** is the number of its first byte.

```text
address      1000        1004        1008
           [   7   ]   [   3   ]   [       ]
name          x           y
```

(Real addresses look like `0x7ffd2ce43740`, and are different at each run. We use small ones.)

Two symbols:

- `&x`: "**where** is x?" → 1000.
- `*p`: "**what's at** the address that's in p?"

```c
#include <stdio.h>

int main(void) {
    int x = 7, y = 3;
    int *p = &x;                 /* p holds the address of x */
    printf("%d %d\n", x, *p);
    *p = 8;                      /* go to where p points, and write there */
    printf("%d\n", x);
    p = &y;                      /* p now holds another address */
    *p = 9;
    printf("%d %d\n", x, y);
}
```

```output
7 7
8
8 9
```

With boxes:

```text
int *p = &x;          p [1000] ──→ x [ 7 ]      y [ 3 ]

*p = 8;               p [1000] ──→ x [ 8 ]      y [ 3 ]     the box AT THE END of the arrow changes

p = &y;               p [1004] ───────────────→ y [ 3 ]     the ARROW changes, x stays 8

*p = 9;               p [1004] ───────────────→ y [ 9 ]
```

This is the most important picture of the chapter. **`p = …` turns the arrow. `*p = …` changes what's at the end of it.** Once this is clear, you have understood pointers.

The star is confusing because it's used for two things. In `int *p` it's part of the *type*: "p is an address of an int". In `*p = 8` it's an *action*: "go there".

## What for? First: letting others change your things

Functions get copies ([previous chapter](by-hand.md)). So this doesn't work:

```c
#include <stdio.h>

void swap_wrong(int a, int b) { int t = a; a = b; b = t; }
void swap(int *a, int *b) { int t = *a; *a = *b; *b = t; }

int main(void) {
    int x = 1, y = 2;
    swap_wrong(x, y);
    printf("%d %d\n", x, y);
    swap(&x, &y);                /* not the values, but where they are */
    printf("%d %d\n", x, y);
}
```

```output
1 2
2 1
```

```text
swap_wrong:   x [1]   y [2]          a [1]→[2]   b [2]→[1]        copies swapped, thrown away

swap:         x [1] ←── a [address of x]
              y [2] ←── b [address of y]                          works on the originals
```

The address is copied as well. But a copy of an address leads to the same house.

Now you know why it's `scanf("%d", &x)`: `scanf` is to write into *your* box, so it needs the address.

With structs you'll constantly see the arrow: `b->pages` is short for `(*b).pages`, "go there and take the field".

```c
#include <stdio.h>

typedef struct { int pages, read; } Book;

void read_on(Book *b, int n) {
    b->read += n;
    if (b->read > b->pages) b->read = b->pages;
}

int main(void) {
    Book dune = {600, 0};
    read_on(&dune, 150);
    read_on(&dune, 500);
    printf("%d of %d\n", dune.read, dune.pages);
}
```

```output
600 of 600
```

## Arrays and pointers

If you use an array's name, you usually get *the address of its first box*. `p + 1` means "one **item** further", not one byte:

```c
#include <stdio.h>

int sum(const int *p, int n) {               /* gets only the address: length must come along */
    int s = 0;
    for (int i = 0; i < n; i++) s += p[i];
    return s;
}

int main(void) {
    int a[4] = {10, 20, 30, 40};
    int *p = a;                              /* the same as &a[0] */
    printf("%d %d %d\n", *p, *(p + 1), p[2]);
    p = p + 1;                               /* turn the arrow to the next one */
    printf("%d %d\n", *p, p[2]);
    printf("sum %d, of the last two %d\n", sum(a, 4), sum(a + 2, 2));
}
```

```output
10 20 30
20 40
sum 100, of the last two 70
```

```text
         a[0]  a[1]  a[2]  a[3]
        [ 10 ][ 20 ][ 30 ][ 40 ]
          ↑     ↑
          a     p  (after p = p + 1)      so p[2] is a[3]
```

`p[i]` means exactly `*(p + i)`: "go i items further, and look". That's also why counting starts at 0: the first is 0 steps away.

## Memory that you ask for: malloc and free

The boxes in a function are gone when it ends. What if something has to live longer, or you only know while running how much you need? Then you ask for memory from the **heap**:

```text
int *a = malloc(3 * sizeof *a);

stack (gone at the end of the function)      heap (stays until you give it back)
a [ 5000 ] ───────────────────────────────→  5000: [ ? ][ ? ][ ? ]
```

- `malloc(bytes)` looks for free space, and gives you the *address*. The contents are rubbish.
- `sizeof *a` is the size of one item.
- If there's no space, you get `NULL`, the address of nothing. Check for it.
- `free(a)` gives it back. **Exactly once, and don't touch it afterwards.**

A list that grows, which you use in every other language without thinking about it:

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct { int *data; int used, space; } List;

void push(List *l, int x) {
    if (l->used == l->space) {                                  /* full: get twice as much */
        l->space = l->space ? l->space * 2 : 1;
        int *bigger = realloc(l->data, l->space * sizeof *bigger);   /* new space, copies the old contents */
        if (!bigger) exit(1);
        l->data = bigger;                                       /* it may have moved! */
        printf("  now space for %d\n", l->space);
    }
    l->data[l->used++] = x;
}

int main(void) {
    List l = {NULL, 0, 0};
    for (int i = 1; i <= 5; i++) { push(&l, i * i); printf("pushed %d\n", i * i); }
    for (int i = 0; i < l.used; i++) printf("%d ", l.data[i]);
    printf("\n");
    free(l.data);
}
```

```output
  now space for 1
pushed 1
  now space for 2
pushed 4
  now space for 4
pushed 9
pushed 16
  now space for 8
pushed 25
1 4 9 16 25
```

"It may have moved" is worth remembering. An old pointer into the list then points to memory that no longer belongs to you. In C you notice this in production, and in Rust [the compiler refuses](../rust/ownership-by-hand.md).

## Boxes that point to boxes

If a struct contains a pointer to the *next* one of its kind, you get a chain, a **linked list**:

```text
first ──→ [ 1 | ●─]──→ [ 2 | ●─]──→ [ 3 | NULL ]
```

```c
#include <stdio.h>
#include <stdlib.h>

typedef struct Node { int value; struct Node *next; } Node;

Node *put_in_front(Node *first, int value) {
    Node *n = malloc(sizeof *n);
    if (!n) exit(1);
    n->value = value;
    n->next = first;                    /* 1. the new one points to the old first */
    return n;                           /* 2. and is the first itself */
}

int main(void) {
    Node *first = NULL;
    for (int i = 3; i >= 1; i--) first = put_in_front(first, i);

    for (Node *n = first; n != NULL; n = n->next) printf("%d ", n->value);
    printf("\n");

    while (first) {
        Node *next = first->next;       /* remember BEFORE you free */
        free(first);
        first = next;
    }
}
```

```output
1 2 3
```

`n = n->next` is the step along the chain: turn the arrow to where the present one points. Trees and graphs work the same way, only with several arrows.

## The five ways to crash

| Mistake | Looks like | What happens |
|---|---|---|
| Pointer never set | `int *p; *p = 5;` | writes to a random place |
| Following NULL | `Node *n = NULL; n->value` | "Segmentation fault", at once |
| Address of something gone | `int *f(void) { int x = 5; return &x; }` | points into a box that no longer exists |
| Used after `free` | `free(p); *p = 1;` | often works for *weeks*, then it doesn't |
| `free` forgotten, or twice | | memory fills up; or broken |

The worst are those that *seem* to work. So always compile with `-g -fsanitize=address`. For "used after `free`" you then get (shortened):

```text
ERROR: AddressSanitizer: heap-use-after-free
READ of size 4
    #0 in main uaf.c:8                    ← here you used it
freed by thread T0 here:
    #1 in main uaf.c:7                    ← here you gave it back
previously allocated by thread T0 here:
    #1 in main uaf.c:5                    ← here you got it
```

Three line numbers, and the whole story is told. Look for *your* file name, and ignore the rest.

## Reading pointer types

Read them from right to left:

| | |
|---|---|
| `int *p` | p is a pointer to int |
| `const int *p` | … to an int that I don't change (promise to the caller) |
| `int **p` | pointer to a pointer to int |
| `char *s` | pointer to a character, usually the first of a text |
| `void *p` | an address, type unknown |

If in doubt, *draw it*. This isn't a crutch for beginners. Professionals draw too.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Pointer | Box with an address in it |
| Dereference | Go to the address (`*p`) |
| NULL | Address of nothing |
| Stack, heap | Boxes of the running functions; memory you ask for |
| Dangling pointer | Points to something that no longer exists |
| Use after free, double free | Used, or given back, after it was given back |
| Memory leak | Never given back |
| Segfault | Access to an address that isn't yours |
| Out parameter | Pointer through which a function returns something |

## Exercises

Draw each one first.

1. `int a = 1, b = 2; int *p = &a, *q = &b; *p = *q; p = q; *p = 5;` What are a and b?
2. Write `void min_max(const int *a, int n, int *min, int *max)`.
3. What's wrong here? `char *hello(void) { char text[] = "hi"; return text; }`
4. Write a function that gives the length of a linked list. Then one that turns it round.
5. In the last program, remove the line `Node *next = first->next;` and write `first = first->next` after `free`. Run it with the sanitizer.

<details><summary>Answers</summary>

1. After `*p = *q`: a = 2. `p = q` only turns the arrow. `*p = 5` hits b. So a = 2, b = 5.
2. `*min = *max = a[0]; for (int i = 1; i < n; i++) { if (a[i] < *min) *min = a[i]; if (a[i] > *max) *max = a[i]; }`
3. `text` lives in the function and is gone when it returns. The caller gets an address without a house.
4. Turning round with three arrows: `Node *before = NULL; while (first) { Node *next = first->next; first->next = before; before = first; first = next; } return before;`
5. `heap-use-after-free`: you read the arrow from a node you've just given back.

</details>

## Going deeper

- *Understanding and Using C Pointers*, Richard Reese.
- pythontutor.com, set to C: the arrows of your own program.
- "Pointer Fun with Binky", Nick Parlante (Stanford): three minutes, clay animation, unforgettable.
