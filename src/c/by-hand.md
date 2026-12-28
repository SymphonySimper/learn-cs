# C, step by step

This chapter goes through C slowly. You've programmed before, so you know what a loop is. What's new in C is that you must know *where things are in memory*, and nobody stops you if you're wrong. We draw that memory as boxes. The [next chapter](c-basics.md) goes over the same ground again, faster and more completely.

**Type every program yourself.** Then break it on purpose, and read what the compiler says.

## The smallest program

```c
#include <stdio.h>

int main(void) {
    printf("hello\n");
    return 0;
}
```

```output
hello
```

Here it is line by line:

- `#include <stdio.h>`: "I want to use the input and output functions". Without it, the compiler doesn't know `printf`.
- `int main(void)`: every program begins in `main`. `int`: it gives back a whole number. `void`: it takes nothing.
- `printf("hello\n");`: print. `\n` is the end of the line. Every statement ends with a **semicolon**.
- `return 0;`: this tells the system "all went well". Any other number means an error.

C has to be **compiled**: a program turns your text into a file the machine can run.

```bash
gcc -std=gnu17 -Wall -Wextra -g -fsanitize=address,undefined hello.c -o hello
```

```bash
./hello
```

`-Wall -Wextra` switches on warnings, and `-fsanitize=...` has the program watch itself while running. Without these two, C hides your mistakes from you. Always use them while learning.

## Variables are boxes

```c
#include <stdio.h>

int main(void) {
    int apples = 5;
    int pears = apples;          /* COPY the number into a new box */
    apples = apples + 2;
    double price = 0.5;
    char grade = 'A';
    printf("%d apples, %d pears\n", apples, pears);
    printf("price %.2f, grade %c\n", price, grade);
    printf("together %.1f\n", (apples + pears) * price);
}
```

```output
7 apples, 5 pears
price 0.50, grade A
together 6.0
```

Each variable is a **box** of a fixed size, with a name and a type. The type says how large the box is and how to read its contents.

```text
after "int pears = apples"        after "apples = apples + 2"

apples  [ 5 ]                     apples  [ 7 ]
pears   [ 5 ]                     pears   [ 5 ]      its own box, so unchanged
```

`apples = apples + 2` isn't an equation. Read it from right to left: *calculate* `apples + 2`, *then put* the result into the box.

**A box without a value holds rubbish.** `int x;` doesn't mean 0. It means "whatever happens to be there". So always write `int x = 0;`.

`printf` fills in the gaps in order. The letter must match the type:

| Placeholder | For |
|---|---|
| `%d` | `int` |
| `%ld` | `long` |
| `%zu` | sizes (`size_t`, from `sizeof`) |
| `%f`, `%.2f` | `double`; with 2 decimals |
| `%c` | one character |
| `%s` | text |
| `%p` | an address |

## Two traps with numbers

```c
#include <stdio.h>

int main(void) {
    printf("%d\n", 7 / 2);              /* int / int = int: the rest is cut off */
    printf("%d\n", 7 % 2);              /* the remainder */
    printf("%.1f\n", 7 / 2.0);          /* one of them a double: normal division */
    int done = 3, all = 4;
    printf("%d%%\n", done / all * 100);       /* 0 * 100 */
    printf("%d%%\n", done * 100 / all);       /* first multiply */
}
```

```output
3
1
3.5
0%
75%
```

Dividing whole numbers gives a whole number. The fourth line is a mistake everyone makes once.

## Deciding and repeating

```c
#include <stdio.h>

int main(void) {
    int n = 6, steps = 0;
    while (n != 1) {
        printf("%d ", n);
        if (n % 2 == 0) {
            n = n / 2;
        } else {
            n = 3 * n + 1;
        }
        steps++;                         /* the same as steps = steps + 1 */
    }
    printf("1, after %d steps\n", steps);

    for (int i = 0; i < 3; i++) {        /* start; as long as; after each round */
        printf("round %d\n", i);
    }
}
```

```output
6 3 10 5 16 8 4 2 1, after 8 steps
round 0
round 1
round 2
```

Read a `for` in this order: do the start *once*. Then: check the condition, run the body, do the step, check again. It counts 0, 1, 2, three rounds. Counting from 0 to below n is the habit in C, and you'll see why with arrays.

**The classic**: `if (n = 1)` with a single `=` doesn't *compare*, it *assigns*, and then counts as true. `-Wall` warns you.

## Functions work with copies

```c
#include <stdio.h>

int add_tax(int cents) {                 /* takes an int, gives back an int */
    cents = cents * 119 / 100;           /* changes ITS OWN box */
    return cents;
}

int main(void) {
    int price = 1000;
    int total = add_tax(price);
    printf("price %d, total %d\n", price, total);
}
```

```output
price 1000, total 1190
```

When a function is called, it gets new boxes of its own, and the values are *copied* into them:

```text
main:      price [ 1000 ]
                    │ copied
add_tax:   cents [ 1000 ] → [ 1190 ] ──return──→  total [ 1190 ]
```

`price` in `main` is unchanged. This is true of *everything* in C. If a function is to change something of yours, it must be told *where* your box is. This is what [pointers](pointers-by-hand.md) are for.

When a function ends, its boxes are gone.

A function must be known *before* it's used. So either write it further up, or announce it: `int add_tax(int cents);` at the top (a **prototype**). A header file (`.h`) is mostly a collection of these.

## Arrays: boxes in a row

```c
#include <stdio.h>

int main(void) {
    int rain[5] = {3, 0, 7, 2, 4};       /* five ints side by side */
    int sum = 0, most = rain[0];
    for (int i = 0; i < 5; i++) {
        sum += rain[i];
        if (rain[i] > most) most = rain[i];
    }
    rain[1] = 9;                         /* the SECOND one: we count from 0 */
    printf("sum %d, most %d, second %d\n", sum, most, rain[1]);
}
```

```output
sum 16, most 7, second 9
```

```text
index     0    1    2    3    4
rain    [ 3 ][ 0 ][ 7 ][ 2 ][ 4 ]
```

Five boxes, the last has number **4**. `rain[5]` doesn't exist, but C lets you write it. It then reads whatever lies behind, or *writes over it*. No error, just a wrong value, or a crash somewhere quite different. In C, watching the bounds is **your** job. (The sanitizer finds it: `index 5 out of bounds for type 'int [5]'`.)

An array doesn't know its own length either. You must always remember it alongside.

## Text is an array of characters

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    char word[] = "tea";
    printf("%s has %zu letters and takes %zu bytes\n", word, strlen(word), sizeof word);
    for (int i = 0; i < 4; i++) printf("%d ", word[i]);
    printf("\n");
    word[0] = 's';
    printf("%s\n", word);
    printf("same? %s\n", strcmp(word, "sea") == 0 ? "yes" : "no");
}
```

```output
tea has 3 letters and takes 4 bytes
116 101 97 0 
sea
same? yes
```

```text
word   [ 't' ][ 'e' ][ 'a' ][ 0 ]
```

At the end there's an invisible **0**, and that's how every function knows where the text ends. So a text of 3 letters needs **4** bytes. If the 0 is missing, `printf` reads on until it happens to find one.

Characters are numbers: `'t'` is 116. And `==` doesn't compare texts, but their *addresses*. Use `strcmp`, which gives 0 if they're the same.

## Structs: things that belong together

```c
#include <stdio.h>

struct Book {
    char title[20];
    int pages;
    int read;
};

int left(struct Book b) { return b.pages - b.read; }        /* gets a copy of the whole thing */

int main(void) {
    struct Book b = {"Dune", 600, 0};
    b.read = 150;                                           /* a dot leads to a field */
    printf("%s: %d pages left\n", b.title, left(b));

    struct Book shelf[2] = {{"Emma", 400, 400}, b};         /* an array of them */
    for (int i = 0; i < 2; i++) printf("%s %d/%d\n", shelf[i].title, shelf[i].read, shelf[i].pages);
}
```

```output
Dune: 450 pages left
Emma 400/400
Dune 150/600
```

A **struct** is a box with compartments. With `typedef struct { … } Book;` you can write `Book` rather than `struct Book`, and you'll see both.

## Reading what the compiler says

Here's a program with two mistakes:

```c,ignore
int main(void) {
    int apples = 5
    printf("%d\n", aples);
}
```

```text
a.c:5:5: error: expected ',' or ';' before 'printf'
    5 |     printf("%d\n", aples);
      |     ^~~~~~
```

- `a.c:5:5` means file, line and column.
- It complains about line **5**, but the semicolon is missing on line **4**. The compiler only noticed it at the next word. *So always look at the line before, too.*
- It doesn't mention `aples` yet. Repair the **first** error, compile again, and don't read the rest: it's often only a consequence.

Compile again, and you get:

```text
b.c:5:20: error: 'aples' undeclared (first use in this function); did you mean 'apples'?
```

Take **warnings** just as seriously: `format '%d' expects argument of type 'int', but argument 2 has type 'double'` compiles, and prints rubbish.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Declare, initialise | Create the box; put in the first value |
| Compile | Turn the text into a program that runs |
| Header, prototype | File of announcements; one announcement |
| Pass by value | The function gets a copy |
| Index, out of bounds | Position from 0; beyond the end |
| Terminator, NUL | The 0 at the end of a text |
| Scope | Where in the program a name is valid |
| Sanitizer | Checks that run along with the program |

## Exercises

1. What does this print? First on paper, with boxes: `int a = 1, b = 2; a = b; b = a; printf("%d %d\n", a, b);`
2. Swap two variables. How many boxes do you need?
3. Write `int count(char text[], char c)`, which counts how often a character occurs. How do you know where to stop?
4. Turn an array round in place: `1 2 3 4 5` → `5 4 3 2 1`.
5. Access `rain[5]`, once without and once with `-fsanitize=address,undefined`.

<details><summary>Answers</summary>

1. `2 2`. The 1 is lost as soon as `a = b` runs.
2. Three: `int t = a; a = b; b = t;`
3. `int n = 0; for (int i = 0; text[i] != 0; i++) if (text[i] == c) n++; return n;`
4. `for (int i = 0; i < n / 2; i++) { int t = a[i]; a[i] = a[n-1-i]; a[n-1-i] = t; }`. Only up to the middle, or you turn it back again.

</details>

## Going deeper

- *C Programming: A Modern Approach*, K. N. King. Patient and thorough, the best for beginning.
- pythontutor.com also runs C: it draws the boxes for you, step by step.
- cs50.harvard.edu: weeks 1 to 5 are C, as free videos.
