# Lexing and parsing

If words like token and AST are new to you, begin with [how a language works](by-hand.md).

In the next chapters we build a small programming language, in C. It has numbers, variables, `if`, `while` and functions. This chapter turns text into structure.

```text
source text --lexer--> tokens --parser--> syntax tree --compiler--> bytecode --> run
```

## Lexing

The **lexer** (or scanner, tokenizer) groups characters into **tokens** and throws away spaces and comments:

```text
total = total + 12;      ->     IDENT(total)  '='  IDENT(total)  '+'  NUMBER(12)  ';'
```

Tokens are regular languages, so a finite automaton can do it. By hand, it is a loop that looks at the first character and takes as much as fits (**maximal munch**: `>=` is one token, not two).

## Parsing with precedence

For statements, **recursive descent** is natural: one function per grammar rule. For expressions, a function per precedence level is tedious. **Pratt parsing** (precedence climbing) does it with one function and a table of numbers. To parse an expression whose operators bind at least as tightly as `min`:

1. Parse a prefix: a number, a name, brackets, a minus.
2. While the next token is an operator with precedence ≥ `min`: take it, parse the right side with a higher `min`, and combine.

```c
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct Node { char op; double num; struct Node *l, *r; } Node;
static const char *src;

static Node *node(char op, double num, Node *l, Node *r) {
    Node *n = malloc(sizeof *n);
    if (!n) abort();
    *n = (Node){op, num, l, r};
    return n;
}
static char peek(void) { while (isspace((unsigned char)*src)) src++; return *src; }

static int precedence(char op) {
    switch (op) {
    case '+': case '-': return 1;
    case '*': case '/': return 2;
    case '^':           return 4;
    default:            return 0;             /* not an operator */
    }
}

static Node *expr(int min) {
    Node *left;
    char c = peek();
    if (c == '(') {
        src++;
        left = expr(1);
        if (peek() != ')') { printf("expected ) at \"%s\"\n", src); exit(0); }
        src++;
    } else if (c == '-') {
        src++;
        left = node('-', 0, node('n', 0, NULL, NULL), expr(3));
    } else if (isdigit((unsigned char)c)) {
        char *end;
        left = node('n', strtod(src, &end), NULL, NULL);
        src = end;
    } else { printf("unexpected \"%s\"\n", src); exit(0); }

    for (int p; (p = precedence(peek())) >= min && p; ) {
        char op = *src++;
        /* p + 1: equal operators to the right may not be taken: (a-b)-c.
           p for ^, so that they are: a^(b^c). */
        left = node(op, 0, left, expr(op == '^' ? p : p + 1));
    }
    return left;
}

static void show(const Node *n) {
    if (n->op == 'n') { printf("%g", n->num); return; }
    printf("(%c ", n->op); show(n->l); printf(" "); show(n->r); printf(")");
}

int main(void) {
    const char *tests[] = {"1 + 2 * 3", "1 - 2 - 3", "2 ^ 3 ^ 2", "-(1 + 2) * 3", "1 + * 2"};
    for (int i = 0; i < 5; i++) {
        src = tests[i];
        Node *n = expr(1);
        printf("%-14s ", tests[i]); show(n); printf("\n");
    }
}
```

```output
1 + 2 * 3      (+ 1 (* 2 3))
1 - 2 - 3      (- (- 1 2) 3)
2 ^ 3 ^ 2      (^ 2 (^ 3 2))
-(1 + 2) * 3   (* (- 0 (+ 1 2)) 3)
unexpected "* 2"
```

The output shows the **abstract syntax tree** (AST), written in the style of Lisp. Lisp programs are written as trees to begin with, so Lisp hardly needs a parser.

"Abstract" means that brackets, commas and spaces are gone. A tool that formats code needs them, and uses a **concrete** (lossless) syntax tree.

## Statements

Here is recursive descent, as pseudocode:

```text
statement():
    if next is "if":     take it; c = expr(); a = block(); b = "else"? block()
    if next is "while":  take it; c = expr(); body = block()
    if next is "{":      block()
    otherwise:           e = expr(); expect ";"
```

It reads like the grammar. That is why handwritten parsers are popular.

## Error messages

A parser that stops at the first error with "syntax error" is easy. A good one

- says where, what it expected, and what it found;
- remembers where the opening bracket was that is not closed;
- **recovers**: skips to the next `;` or `}` and goes on, to report more than one error;
- does not drown you in errors that follow from the first.

Editors go further. They must parse *broken* code after each key press. **Incremental** parsers such as **Tree-sitter** update only the changed part of the tree. Based on this, a **language server** offers completion, renaming and jumping to definitions. The **language server protocol** (LSP) lets one server work with every editor, so instead of m editors × n languages you need m + n.

## Tools or by hand?

**Parser generators** (Bison, ANTLR) take a grammar and produce a parser, and tell you about ambiguities. **Parser combinators** (Parsec, `nom`) build large parsers from small functions, in ordinary code. For your own little format: first ask whether JSON or TOML will do.

## Interpreting the tree

The simplest way to run it: walk the tree. `eval(node)`: for a number, return it; for `+`, evaluate both children and add. A **tree-walking interpreter** takes a page of code. It is slow, because it chases pointers and decides at every node anew. The next chapter does better.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Lexer, tokenizer | Characters to tokens |
| AST / CST | The essential / the complete syntax tree |
| Recursive descent | One function per rule |
| Pratt parser, precedence climbing | Expressions by operator strength |
| Lookahead | Tokens that may be seen before deciding |
| Error recovery | Going on after a mistake |
| LSP | Language server protocol |
| Tree-sitter | An incremental parser library used by editors |
| S-expression | A tree in brackets, as in Lisp |

## Exercises

1. Write `eval` for the tree above.
2. Add comparison operators `<` and `=`. Which precedence do they get?
3. Add function calls `f(x, y)`. Where in the loop do they fit?
4. Why is `x<y>(z)` hard to parse in C++, and how does Rust avoid it?

<details><summary>Answers</summary>

1. `switch (n->op) { case 'n': return n->num; case '+': return eval(n->l) + eval(n->r); … }`
2. Lower than `+`, so that `a + 1 < b` groups as `(a + 1) < b`. Shift the others up.
3. An opening bracket *after* an expression is like an operator with the highest precedence: parse arguments until `)`, then make a call node.
4. It could be a template call or two comparisons. In expressions, Rust demands `x::<y>(z)`, the "turbofish".

</details>

## Going deeper

- *Crafting Interpreters*, Robert Nystrom. Free online. If you read one book from this list, take this one. It covers this and the next two chapters completely.
- "Simple but Powerful Pratt Parsing", Alex Kladov (blog).
