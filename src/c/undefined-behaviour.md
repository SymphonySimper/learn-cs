# Undefined behaviour and memory bugs

Most languages answer a mistake with an error. C and C++ often answer with nothing at all. The standard lists around two hundred situations in which the behaviour is **undefined** (UB), and says that then *the whole program* has no meaning any more. This chapter explains why such a rule exists, how it bites, and how to defend yourself.

## Three grades

| Grade | Meaning | Example |
|---|---|---|
| Implementation-defined | The compiler chooses, and documents it | the size of `int` |
| Unspecified | One of several options, no need to tell | the order in which arguments are evaluated |
| Undefined | No requirements at all | reading past an array |

## Why anybody would want this

In 1989, machines differed widely in what they did on overflow or on bad addresses. Demanding one behaviour would have made C slow on half of them. So the standard said nothing.

Later, compilers turned this into a tool. "Undefined" means that the programmer *promises* that it never happens, so the optimiser may assume so. For example, from

```c
for (int i = 0; i <= n; i++) ...
```

it may conclude that i never overflows, so the loop ends, and it can be vectorised. That is useful. But the same reasoning can delete your code.

## When the optimiser reasons with your mistakes

```c
int overflows(int x) {
    return x + 100 < x;       /* "did it wrap around?" */
}
```

Signed overflow is undefined, so the compiler may assume that `x + 100` is never less than x. It compiles this to `return 0`. The check for the error was removed *because* the error is assumed to be impossible.

```c
void f(int *p) {
    int v = *p;               /* p is used, so it cannot be NULL */
    if (!p) return;           /* therefore this is deleted */
    use(v);
}
```

A bug of this form was in the Linux kernel in 2009, and could be exploited. The kernel is now built with an option that switches this deduction off.

Compare the right way to check for overflow:

```c
#include <limits.h>
#include <stdio.h>

int main(void) {
    int a = INT_MAX, sum;
    if (a > INT_MAX - 100) printf("would overflow (checked first)\n");
    if (__builtin_add_overflow(a, 100, &sum)) printf("overflowed (built-in)\n");
    unsigned u = UINT_MAX;
    printf("unsigned wraps, and that is defined: %u\n", u + 1);
}
```

```output
would overflow (checked first)
overflowed (built-in)
unsigned wraps, and that is defined: 0
```

The results of UB often appear *before* the faulty line, far away from it, only at `-O2`, or only when you remove a `printf`. If your program works with `-O0` and not with `-O2`, suspect UB and not the compiler.

## The list you need

| Undefined | Do this |
|---|---|
| Access outside of an array | check the index; pass lengths |
| Use after free, double free | clear ownership; set pointers to NULL |
| Using an uninitialised variable | give every variable a value |
| Signed overflow | check before, or compute in a larger type |
| Shifting by the width or more (`x << 32`) | check the count |
| Dividing by zero, `INT_MIN / -1` | check |
| Data races | locks or atomics |
| Reading memory through the wrong type (**strict aliasing**) | `memcpy` |
| Misaligned pointers | `memcpy` |
| Changing a string literal | use an array |
| Changing a variable twice in one expression, `i = i++` | write two lines |

**Strict aliasing** surprises many. The compiler may assume that an `int *` and a `float *` never point to the same memory. So `*(int *)&some_float` is UB. `memcpy` of four bytes is the correct way, and compilers turn it into a single register move. (`char *` may look at everything.)

## Finding them

**Compiler warnings** cost nothing: `-Wall -Wextra -Wshadow -Wconversion`.

**Sanitizers** add checks to the compiled program:

| Flag | Finds | Slows down by |
|---|---|---|
| `-fsanitize=address` | overflows, use after free, leaks | about 2× |
| `-fsanitize=undefined` | overflow, bad shifts, misalignment, … | little |
| `-fsanitize=thread` | data races | 5–15× |
| `-fsanitize=memory` (Clang) | use of uninitialised values | 3× |

AddressSanitizer puts poisoned zones around each block and marks freed memory. Try it with this program:

```c,ignore
#include <stdlib.h>
int main(void) {
    int *v = malloc(4 * sizeof *v);
    v[4] = 1;                    /* one too far */
    free(v);
}
```

```text
==1234==ERROR: AddressSanitizer: heap-buffer-overflow on address ...
WRITE of size 4 at ...
    #0 in main overflow.c:4
0x... is located 0 bytes after 16-byte region
allocated by thread T0 here:
    #1 in main overflow.c:3
```

You get the line of the error *and* the line where the memory came from.

**Valgrind** checks an unchanged binary, at 20 to 50 times the running time. **Static analysers** (`gcc -fanalyzer`, Clang's analyser) search without running.

**Fuzzing** is the strongest: a tool feeds your function millions of mutated inputs, watches which branches each reaches, and keeps the ones that reach new code. Together with sanitizers, this finds bugs that no human would think of. Any code that parses untrusted input should be fuzzed.

## Why it matters to everyone

Microsoft and the Chromium project have both reported that about 70% of their serious security bugs were memory safety errors. Each one is a small UB, which an attacker turns into control over the machine. That number is the main argument for languages where these mistakes cannot happen, or do not compile. **Memory safety** means precisely this: no program accepted by the compiler can access memory it should not.

Rust has UB too, but only inside blocks marked `unsafe`. That narrows the places to search from everywhere to a few.

## Jargon you can now read

| Term | Meaning |
|---|---|
| UB | Undefined behaviour: the program has lost all meaning |
| Nasal demons | A joke: UB may even make demons fly out of your nose |
| ASan, UBSan, TSan, MSan | The sanitizers |
| Strict aliasing | Pointers of different types are assumed not to overlap |
| Type punning | Reading the same bytes as another type |
| Fuzzing | Testing with masses of generated inputs |
| Heisenbug | A bug that disappears when you look for it |
| Miscompilation | What people wrongly suspect when they have UB |

## Exercises

1. Is `unsigned x = 0; x--;` UB?
2. A function works, but fails as soon as you delete an unrelated `printf`. Name two possible causes.
3. Rewrite safely: `if (len + header_size > buffer_size) return -1;`, with all of them `size_t` and `len` from the network.
4. Why does a language with a garbage collector not need rules about freed memory?

<details><summary>Answers</summary>

1. No. It wraps to `UINT_MAX`.
2. An uninitialised variable or an overflowing buffer: the `printf` changed what lies on the stack. Or a race: it changed the timing.
3. The sum can wrap to a small number. `if (header_size > buffer_size || len > buffer_size - header_size) return -1;`
4. Memory is only reclaimed when no pointer leads to it any more, so a dangling pointer cannot exist.

</details>

## Going deeper

- "What Every C Programmer Should Know About Undefined Behavior", Chris Lattner (LLVM blog, three parts).
- John Regehr's blog, *Embedded in Academia*.
- The documentation of libFuzzer or AFL++.
