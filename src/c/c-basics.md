# C in one long sitting

If C is new to you, or never quite sat, begin with [C, step by step](by-hand.md).

C was made around 1972 to write Unix. It is small, and it maps closely to the machine you now know. Operating systems, databases, language runtimes and most of the world's infrastructure are written in it. All other languages speak to each other through its conventions. Learn it even if you never use it professionally: after C, nothing in other languages is magic.

Since you can already program, we go quickly.

## A complete program

```c
#include <stdio.h>              // paste in the declarations of printf etc.

#define LIMIT 5                 // textual replacement before compiling

static int square(int x) {      // static: visible only in this file
    return x * x;
}

int main(void) {                // the program starts here
    for (int i = 1; i <= LIMIT; i++) {
        printf("%d squared is %d\n", i, square(i));
    }
    return 0;                   // 0 tells the shell "success"
}
```

```output
1 squared is 1
2 squared is 4
3 squared is 9
4 squared is 16
5 squared is 25
```

Compile and run with warnings on. Always:

```bash
gcc -std=gnu17 -Wall -Wextra -g -fsanitize=address,undefined hello.c -o hello && ./hello
```

`-g` adds information for debuggers. The **sanitizers** add checks that catch most memory errors at run time. Use them all the time while you learn.

## Types

| Type | Typical size | Note |
|---|---|---|
| `char` | 1 byte | a small integer; may be signed or unsigned |
| `short`, `int`, `long`, `long long` | 2, 4, 8, 8 | `long` is 4 bytes on Windows |
| `float`, `double` | 4, 8 | |
| `_Bool` / `bool` | 1 | from `<stdbool.h>` before C23 |
| `size_t` | 8 | unsigned; for sizes and indices |
| `int32_t`, `uint64_t`, … | as named | from `<stdint.h>`; use these when size matters |

The standard only promises minimum sizes. This is why portable code uses `<stdint.h>`.

A `const` variable cannot be changed through that name. An `enum` gives names to integers. `typedef` gives a type a second name.

**Integer promotion:** in arithmetic, anything smaller than `int` becomes `int` first. If signed meets unsigned of the same size, both become unsigned, which caused the `-1 < 1u` surprise.

## Control flow

`if`, `while`, `for`, `do … while`, `break` and `continue` work as in most languages that copied C. Any nonzero value counts as true.

`switch` jumps to a case and then *keeps going* unless you write `break`:

```c
switch (op) {
case '+': result = a + b; break;
case '-': result = a - b; break;
default:  return -1;
}
```

`goto` exists. It has one respectable use in C: jumping to the clean-up code at the end of a function when something fails.

## Structs

```c
#include <stdio.h>

typedef struct {
    double x, y;
} Point;

typedef struct {
    Point centre;
    double radius;
} Circle;

int contains(const Circle *c, Point p) {
    double dx = p.x - c->centre.x, dy = p.y - c->centre.y;
    return dx * dx + dy * dy <= c->radius * c->radius;
}

int main(void) {
    Circle c = {.centre = {1, 2}, .radius = 5};
    Point p = {4, 6}, q = {5, 6};
    printf("%d %d, size %zu\n", contains(&c, p), contains(&c, q), sizeof c);
}
```

```output
1 0, size 24
```

- A struct is its fields laid out one after another, plus padding. There is nothing hidden in it.
- Structs are **copied** when assigned or passed. To avoid the copy, or to let a function change the original, pass a pointer: `&c` takes the address, and `c->radius` means `(*c).radius`.

A `union` places its fields on top of each other in the same memory. Together with an `enum` that says which one is valid, you get a **tagged union**, which Rust's `enum` does for you.

## Functions

All arguments are **passed by value**, copied. To return several things, return a struct, or take pointers to write to (**out parameters**).

C has no exceptions. A function reports failure through its return value (often −1 or `NULL`), and the global `errno` tells the reason. You must check, and the compiler will not remind you. A large share of bugs in C programs is an unchecked return value.

A **function pointer** holds the address of a function. This is how C does callbacks:

```c
#include <stdio.h>
#include <stdlib.h>

int by_last_digit(const void *a, const void *b) {
    return *(const int *)a % 10 - *(const int *)b % 10;
}

int main(void) {
    int v[] = {42, 17, 93, 8, 71};
    qsort(v, 5, sizeof v[0], by_last_digit);
    for (int i = 0; i < 5; i++) printf("%d ", v[i]);
    printf("\n");
}
```

```output
71 42 93 17 8
```

`void *` means "address of something, type unknown". It is C's crude form of generic code: the caller and the function have to agree, without help from the compiler.

## The preprocessor

Before compiling, a separate text tool handles all lines that start with `#`:

- `#include` pastes in a file.
- `#define` replaces text. Macros know nothing about types or scope. `#define DOUBLE(x) x + x` makes `DOUBLE(3) * 2` into `3 + 3 * 2`, which is 9. Put parentheses around everything, or write a function instead.
- `#ifdef` includes code depending on conditions, for example the operating system.

**Header files** (`.h`) contain declarations ("this function exists"), and source files (`.c`) contain definitions ("this is what it does"). A header must protect itself from being included twice:

```c
#ifndef STACK_H
#define STACK_H
void stack_push(int value);
#endif
```

## Undefined behaviour

In C, some mistakes do not produce an error. The standard says that the behaviour is **undefined**: anything may happen, including the result that you hoped for, until the day you change the compiler. Reading past an array, using freed memory and overflowing a signed integer are all in that class. There is a chapter about it soon. For now: if something behaves impossibly, turn on the sanitizers.

## What C does not have

No bounds checks, no garbage collector, no classes, no generics (except through macros), no modules, no hash table or growing array in its library, no package manager in the standard. You build it, or find a library. This is what makes C a good teacher.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Declaration / definition | "It exists" / "here it is" |
| Translation unit | One .c file with everything it includes |
| Header guard | Protection against double inclusion |
| Out parameter | A pointer through which a function returns something |
| Tagged union | A union plus a field that says which variant it holds |
| libc | The C standard library (glibc, musl, …) |
| K&R | The authors of the classic book, Kernighan and Ritchie, and their style |
| UB | Undefined behaviour |

## Exercises

1. Write a function that returns both the quotient and the remainder of a division, in two different ways.
2. What does this print? `int a = 5; int b = a++ + 1; printf("%d %d", a, b);`
3. Order the fields to make this smaller: `struct { char a; long b; char c; int d; }`.
4. Write a program that counts the lines, words and characters of its input (`getchar()` reads one character, and returns `EOF` at the end).

<details><summary>Answers</summary>

1. Return a struct `{int quot, rem;}`, or `void divide(int a, int b, int *q, int *r)`.
2. `6 6`. `a++` gives the old value, 5, and then a becomes 6.
3. `long b; int d; char a; char c;` takes 16 bytes instead of 24.
4. You need one piece of state: whether you are inside a word. It is a state machine. Compare your result with `wc`.

</details>

## Going deeper

- *The C Programming Language*, Kernighan and Ritchie. 270 pages, a model of technical writing. Do the exercises.
- *Modern C*, Jens Gustedt. Free online, and up to date.
- cppreference.com, for looking things up.
