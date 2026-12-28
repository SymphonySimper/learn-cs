# Pointers, arrays and memory

If pointers confuse you, begin with [box by box](pointers-by-hand.md).

A pointer is a number: the address of a byte in memory. That is all. The type of the pointer tells the compiler how many bytes to read from there and how to interpret them.

## The two operators

```c
int x = 42;
int *p = &x;     // & : "the address of"
*p = 7;          // * : "the thing at that address". x is now 7
```

```text
 name   address   value
 x      0x1000    7        <--+
 p      0x1008    0x1000   ---+
```

The star has two jobs. In a declaration, `int *p` says that p is a pointer to int. In an expression, `*p` follows the pointer (**dereferences** it).

`NULL` is a pointer to nothing. Following it is a mistake that usually crashes at once, because the lowest page is not mapped.

## Why have them

1. To let a function change something that belongs to the caller.
2. To avoid copying large things.
3. To build structures with links: lists, trees, graphs.
4. To use memory whose size is known only at run time.

```c
#include <stdio.h>

void swap(int *a, int *b) { int t = *a; *a = *b; *b = t; }

int main(void) {
    int x = 1, y = 2;
    swap(&x, &y);
    printf("%d %d\n", x, y);
}
```

```output
2 1
```

## Arrays and pointer arithmetic

An array is a run of equal items in memory without gaps. Adding 1 to a pointer moves it by one *item*, not by one byte. This holds by definition:

```text
a[i]  ==  *(a + i)
```

So indexing starts at 0 because the first item is at distance 0.

When you pass an array to a function, only the address of its first item is passed. The array **decays** to a pointer, and its length is lost. So you always pass the length too:

```c
#include <stdio.h>

long total(const int *v, size_t n) {
    long t = 0;
    for (const int *p = v; p < v + n; p++) t += *p;
    return t;
}

int main(void) {
    int v[] = {3, 1, 4, 1, 5};
    size_t n = sizeof v / sizeof v[0];     /* works only where v is an array */
    printf("%ld, items %zu\n", total(v, n), n);
    printf("%d\n", *(v + 2));
    printf("%td items apart\n", &v[4] - &v[1]);
}
```

```output
14, items 5
4
3 items apart
```

Nothing checks the bounds. `v[10]` reads whatever is there. Most famous security holes come from this one line of the language's design. Safer languages store the length with the pointer (a **fat pointer**, or **slice**) and check.

## Strings

A C string is a pointer to characters, ended by a zero byte:

```text
 'h' 'i' '\0'        "hi" takes three bytes
```

It saves storing the length, and it has cost the world billions. `strlen` must walk through the entire string. Forgetting the byte for the zero is the classic off-by-one bug. And `strcpy` keeps copying until it finds a zero, however small the target.

- Compare with `strcmp(a, b) == 0`. `a == b` compares addresses.
- Use `snprintf`, which knows the size of the target.
- A literal like `"hello"` sits in read-only memory. Writing to it crashes.

Calling `strlen` in a loop condition makes the loop quadratic. This exact bug, with `sscanf`, gave GTA Online minutes of loading time until a player found it in 2021.

## The heap

Local variables live in the stack frame and vanish when the function returns. If something has to live longer, or its size is only known at run time, ask for memory from the **heap**:

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    int *data;
    size_t len, cap;
} Vec;

int vec_push(Vec *v, int value) {
    if (v->len == v->cap) {
        size_t cap = v->cap ? v->cap * 2 : 4;
        int *data = realloc(v->data, cap * sizeof *data);
        if (!data) return -1;                /* the old block is still valid */
        v->data = data;
        v->cap = cap;
    }
    v->data[v->len++] = value;
    return 0;
}

int main(void) {
    Vec v = {0};
    for (int i = 0; i < 10; i++)
        if (vec_push(&v, i * i) != 0) return 1;
    printf("len %zu, cap %zu, last %d\n", v.len, v.cap, v.data[v.len - 1]);
    free(v.data);
}
```

```output
len 10, cap 16, last 81
```

This is the growing array that other languages call `vector`, `Vec`, `ArrayList` or `list`. Doubling the capacity makes each append cheap on average.

This is the contract of the heap:

- Check `malloc` for `NULL`.
- Call `free` exactly once for each block, and never use it again afterwards.
- For each allocation, be clear about **who owns it**, that is, who must free it. C has no way to write that down except in comments. (Rust's main idea is to let the compiler track it.)

The mistakes have names:

| Mistake | Result |
|---|---|
| **Memory leak** | never freed; the program grows |
| **Use after free** | reads or overwrites something else's data |
| **Double free** | corrupts the allocator |
| **Dangling pointer** | a pointer to something that is gone, such as a local variable of a finished function |
| **Buffer overflow** | writing beyond the end |

## Linked structures

```c
#include <stdio.h>
#include <stdlib.h>

struct Node { int value; struct Node *next; };

void push(struct Node **head, int value) {
    struct Node *n = malloc(sizeof *n);
    if (!n) abort();
    *n = (struct Node){value, *head};
    *head = n;
}

/* Removes all nodes with this value. */
void remove_all(struct Node **link, int value) {
    while (*link) {
        struct Node *n = *link;
        if (n->value == value) { *link = n->next; free(n); }
        else link = &n->next;
    }
}

int main(void) {
    struct Node *list = NULL;
    int v[] = {3, 7, 3, 1};
    for (int i = 0; i < 4; i++) push(&list, v[i]);
    remove_all(&list, 3);
    for (struct Node *n = list; n; n = n->next) printf("%d ", n->value);
    printf("\n");
    while (list) { struct Node *n = list; list = n->next; free(n); }
}
```

```output
1 7
```

Look at `struct Node **link`, a pointer to a pointer. It points to *the place that holds the link*, which is either the head variable or some node's `next` field. So the first node needs no special case. When this makes sense to you, you understand pointers.

## Reading declarations

Read from the name outwards, going right first, then left:

| Declaration | Meaning |
|---|---|
| `int *a[10]` | array of 10 pointers to int |
| `int (*a)[10]` | pointer to an array of 10 ints |
| `int (*f)(char)` | pointer to a function that takes char and returns int |
| `const int *p` | the int is read-only |
| `int *const p` | the pointer is read-only |

The website cdecl.org translates them.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Dereference | Follow a pointer |
| Decay | An array turning into a pointer to its first item |
| Fat pointer, slice | A pointer together with a length |
| Null-terminated | Ended by a zero byte |
| Ownership | Being responsible for freeing something |
| Dangling pointer | A pointer to memory that is no longer valid |
| Amortised | Averaged over many operations |
| Intrusive list | A list whose links are inside the items themselves |

## Exercises

1. What is wrong with `char *name(void) { char buf[32]; ...; return buf; }`?
2. Write `size_t my_strlen(const char *s)` using only pointers.
3. Reverse a linked list in place, with no new nodes.
4. Why is `sizeof v` inside `total` above 8, whatever the array's length?

<details><summary>Answers</summary>

1. `buf` is gone when the function returns, so the pointer dangles. Let the caller pass a buffer and its size.
2. `const char *p = s; while (*p) p++; return p - s;`
3. Keep `prev = NULL`. For each node: save `next`, set `node->next = prev`, then `prev = node` and `node = next`. At the end, `prev` is the new head.
4. The parameter is really a pointer, and pointers have 8 bytes.

</details>

## Going deeper

- *Understanding and Using C Pointers*, Richard Reese.
- *The Linux Programming Interface*, Michael Kerrisk, for real-world C on Unix.
- The kernel's `list.h`, an intrusive linked list used all over Linux.
