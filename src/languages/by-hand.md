# How a language works, step by step

You write `total = 2 + 3 * 4`. The processor only knows things like "add register 1 to register 2". Who translates, and how? We follow this one line all the way down. After that, words like *lexer*, *AST*, *bytecode*, *compiler* and *JIT* will each have a place in one picture. The following chapters treat each stage thoroughly.

## The whole way

```text
"total = 2 + 3 * 4"                                text: only characters
        │  1. lexer: letters into words
[total] [=] [2] [+] [3] [*] [4]                    tokens
        │  2. parser: words into a sentence
        =
       / \
   total   +                                       syntax tree (AST)
          / \
         2   *
            / \
           3   4
        │  3. checks: do the names exist? do the types fit?
        │  4. now either …
        ├── run the tree directly                  the simplest interpreter
        ├── make bytecode, and run that            Python, Java, Lua
        └── make machine code                      C, Rust, Go
```

It's like understanding a sentence in a foreign language: recognise the words, understand the grammar, grasp the meaning, and then act on it or translate it.

## 1. The lexer: words

The computer sees 17 single characters. The **lexer** goes from left to right and packs together what belongs together. The rule: if I see a digit, I take all the digits that follow. If I see a letter, I take all letters. Spaces are thrown away. Each piece is a **token**.

It understands nothing. `4 + + total =` gives tokens without complaint. Whether the sentence makes sense is for the next one to say.

## 2. The parser: the tree

`2 + 3 * 4` is a flat row, but it has an inner order: the multiplication *first*. The **parser** makes this order visible by building a tree. What's further *down* is calculated *earlier*.

```text
right:      +              wrong:      *
           / \                        / \
          2   *                      +   4
             / \                    / \
            3   4                  2   3
           = 14                       = 20
```

This tree is the **AST**, the *abstract syntax tree*. Abstract, because brackets and spaces are no longer in it. `2+(3*4)` gives the same tree. The brackets have done their work: they've shaped the tree.

**The AST is the most important data structure in all programming tools.** Not only compilers use it:

- A **formatter** (Prettier, `rustfmt`) builds the tree and prints it again, nicely.
- A **linter** searches the tree for suspicious patterns.
- An **editor** uses it for "rename everywhere", since it knows what's a name and what's only text.
- Babel and TypeScript turn one tree into another, and print JavaScript.

(You can look at the tree of any piece of code at astexplorer.net.)

## 3. Running it: first the simple way

If you have the tree, you can calculate it directly, by [recursion](../algorithms/recursion.md): "the value of a `+` is the value of the left plus the value of the right". This is a **tree-walking interpreter**. Ten lines.

## 4. Bytecode: a list instead of a tree

Jumping around in a tree is slow. So flatten it into a list of tiny commands for an imaginary machine with a stack of plates:

```text
push 2         plates: 2
push 3         plates: 2 3
push 4         plates: 2 3 4
multiply       plates: 2 12        (takes two off, puts one on)
add            plates: 14
store total    plates: empty
```

Do you see how this comes from the tree? *First the left side, then the right side, then the operation itself.* For each node. This is **bytecode**, and the program that runs it is a **virtual machine**. When Python makes `.pyc` files or Java makes `.class` files, this is what's in them.

Here is everything so far in one program:

```c
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---------- 1. lexer ---------- */
typedef struct { char kind; int value; char name[16]; } Token;      /* kind: 'n' number, 'v' name, or + * ( ) = */
Token tokens[50]; int count, at;

void lex(const char *s) {
    while (*s) {
        Token t = {0};
        if (isspace((unsigned char)*s)) { s++; continue; }
        if (isdigit((unsigned char)*s)) { t.kind = 'n'; while (isdigit((unsigned char)*s)) t.value = t.value * 10 + (*s++ - '0'); }
        else if (isalpha((unsigned char)*s)) { t.kind = 'v'; for (int i = 0; isalpha((unsigned char)*s); s++) if (i < 15) t.name[i++] = *s; }
        else t.kind = *s++;
        tokens[count++] = t;
    }
}

/* ---------- 2. parser ---------- */
typedef struct Node { Token t; struct Node *left, *right; } Node;
Node *make(Token t, Node *l, Node *r) { Node *n = malloc(sizeof *n); if (!n) abort(); *n = (Node){t, l, r}; return n; }

Node *sum(void);
Node *atom(void) {                                    /* a number, or something in brackets */
    Token t = tokens[at++];
    if (t.kind == '(') { Node *n = sum(); at++; return n; }
    return make(t, NULL, NULL);
}
Node *product(void) {                                 /* atom * atom * ... */
    Node *n = atom();
    while (tokens[at].kind == '*') { Token t = tokens[at++]; n = make(t, n, atom()); }
    return n;
}
Node *sum(void) {                                     /* product + product + ... : so * is done first */
    Node *n = product();
    while (tokens[at].kind == '+') { Token t = tokens[at++]; n = make(t, n, product()); }
    return n;
}
void show(Node *n, int depth) {
    if (!n) return;
    printf("%*s", depth * 4 + 2, "");
    if (n->t.kind == 'n') printf("%d\n", n->t.value); else printf("%c\n", n->t.kind);
    show(n->left, depth + 1); show(n->right, depth + 1);
}

/* ---------- 3. walk the tree ---------- */
int eval(Node *n) {
    if (n->t.kind == 'n') return n->t.value;
    int l = eval(n->left), r = eval(n->right);
    return n->t.kind == '+' ? l + r : l * r;
}

/* ---------- 4. bytecode and its machine ---------- */
typedef struct { const char *op; int value; } Code;
Code code[50]; int length;
void compile(Node *n) {
    if (n->t.kind == 'n') { code[length++] = (Code){"push", n->t.value}; return; }
    compile(n->left); compile(n->right);              /* first both sides ... */
    code[length++] = (Code){n->t.kind == '+' ? "add" : "multiply", 0};      /* ... then the operation */
}
int run(void) {
    int plates[50], top = 0;
    for (int i = 0; i < length; i++) {
        if (!strcmp(code[i].op, "push")) { plates[top++] = code[i].value; printf("  push %-6d", code[i].value); }
        else {
            int b = plates[--top], a = plates[--top];
            plates[top++] = !strcmp(code[i].op, "add") ? a + b : a * b;
            printf("  %-11s", code[i].op);
        }
        for (int k = 0; k < top; k++) printf(" %d", plates[k]);
        printf("\n");
    }
    return plates[0];
}

int main(void) {
    lex("total = 2 + 3 * 4");
    printf("tokens:");
    for (int i = 0; i < count; i++)
        if (tokens[i].kind == 'n') printf(" [%d]", tokens[i].value);
        else if (tokens[i].kind == 'v') printf(" [%s]", tokens[i].name);
        else printf(" [%c]", tokens[i].kind);
    at = 2;                                           /* skip "total =" */
    Node *tree = sum();
    printf("\ntree:\n"); show(tree, 0);
    printf("walking the tree: %d\n", eval(tree));
    compile(tree);
    printf("bytecode:\n"); int result = run();
    printf("%s is %d\n", tokens[0].name, result);
}
```

```output
tokens: [total] [=] [2] [+] [3] [*] [4]
tree:
  +
      2
      *
          3
          4
walking the tree: 14
bytecode:
  push 2      2
  push 3      2 3
  push 4      2 3 4
  multiply    2 12
  add         14
total is 14
```

Take your time with `sum` and `product`. The trick for "multiplication before addition" is only this: `sum` asks `product` for its parts, so every product is complete before anything gets added.

## 5. Machine code

A **compiler** goes one step further, and produces commands for the *real* processor ([assembly](../machine/assembly.md)):

```text
mov  eax, 3
imul eax, 4          ; eax = 12
add  eax, 2          ; eax = 14
mov  [total], eax
```

At least a naive one does. A good one notices that everything is known beforehand, and writes only `mov [total], 14`. This is **optimising**. For this, compilers use yet another form in between, the **intermediate representation** (IR). It has two advantages:

- *Optimisations* need to be written only once.
- With 10 languages and 5 processors, you need 10 front halves and 5 back halves rather than 50 compilers. **LLVM** is the best-known shared back half: Rust, Swift, Zig and Clang (C, C++) all use it.

```text
 C ──────┐                              ┌── x86 (PC)
 Rust ───┼──→ front end → IR → back end ┼── ARM (phone, Mac)
 Swift ──┘              optimise        └── WebAssembly (browser)
```

When a compiler finds a loop that does the same with many numbers, it can use wide instructions that take eight at once. How that works is in [SIMD and GPUs from the basics](../machine/gpu-by-hand.md).

Finally the **linker** joins your machine code with the libraries (`printf` has to come from somewhere) into one file you can start.

## Compiled or interpreted?

This isn't a property of the *language*, but of the *implementation*, and most are mixtures:

| | What happens |
|---|---|
| C, Rust, Go | machine code before it runs. Quick start, fast, separate file for each kind of processor |
| Python (CPython) | bytecode when loading, then a virtual machine |
| Java, C# | bytecode in advance; while running, the often-used parts become machine code |
| JavaScript (V8) | bytecode at once; hot functions become machine code while running |

This "while running" is called **JIT**, *just in time*. It can use what it has observed: "this was always an integer so far" ([more](codegen.md)).

## What else belongs to a language

- **Runtime**: what's running along with your program: garbage collection, scheduler, start-up. Large in Java and Go, tiny in C.
- **Standard library**: what comes with it.
- **Specification**: the text that says what's valid. Python is defined mostly by its main implementation; C has a standard and dozens of compilers.
- **Self-hosting**: the Rust compiler is written in Rust. How can that be? The first one was written in another language (OCaml), and from then on each version translates the next. This is called **bootstrapping**.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Token, lexer | Word of the source text; finds the words |
| Parser, AST | Finds the structure; the tree of it |
| Interpreter, compiler | Runs it; translates it |
| Bytecode, virtual machine | Commands for an imaginary computer; the program playing it |
| IR | Form in between, for optimising |
| Front end, back end (compiler) | Understands the language; produces for the processor |
| LLVM | Shared back half of many compilers |
| Linker | Joins the parts into a program |
| JIT, AOT | Translating while running; beforehand |
| Runtime | What runs along with it |
| Transpiler | From one language into another of the same level |

## Exercises

1. Draw the tree for `1 * 2 + 3 * 4` and for `1 * (2 + 3) * 4`. Then write down the plate commands for each, and play them through.
2. Add subtraction to the program. Which functions do you have to change?
3. Let names be used in calculations: `total * 2`. What does the interpreter need that it doesn't have yet?
4. Run `python3 -m dis` on a small file, and find `push`, `multiply` and `store` again.

<details><summary>Answers</summary>

1. First: `push 1, push 2, multiply, push 3, push 4, multiply, add` = 14. Second: `push 1, push 2, push 3, add, multiply, push 4, multiply` = 20.
2. `sum` (accept `-` as well), `eval`, `compile`, and `run`. The lexer needn't be changed: it takes any single character.
3. A table from name to value (**environment**, **symbol table**), and an error if the name isn't in it.
4. In Python they're called `LOAD_CONST`, `BINARY_OP` and `STORE_NAME`. (With constants only, Python has already calculated it.)

</details>

## Going deeper

- *Crafting Interpreters*, Robert Nystrom. Free online. It builds a complete language twice, at exactly this pace.
- astexplorer.net and godbolt.org (Compiler Explorer): see the tree and the machine code of your own code.
