# Interpreters and virtual machines

Walking a tree is slow. Compiling to real machine code is work, and different for each CPU. In between is an elegant middle way: compile to the instructions of an *imaginary* machine, and write a small program that runs them. Python, Java, C#, Lua, Ruby and WebAssembly all start like this.

## Bytecode

**Bytecode** is a compact list of simple instructions in one array. It is compared to a tree what an array is compared to a linked list.

**Stack machines** keep intermediate results on a stack. `1 + 2 * 3` becomes:

```text
PUSH 1      stack: 1
PUSH 2      stack: 1 2
PUSH 3      stack: 1 2 3
MUL         stack: 1 6
ADD         stack: 7
```

This is a post-order walk through the tree: operands first, then the operator. This code is easy to generate. The JVM, Python and WebAssembly work this way.

**Register machines** name the slots: `ADD r1, r2, r3`. Fewer but larger instructions, and usually somewhat faster. Lua and Android's old Dalvik work this way.

## A complete little language

Here is a compiler and a virtual machine for a language with variables, arithmetic, comparisons, `if`, `while` and recursive functions of one argument. The compiler has no tree at all: it generates code *while* it parses (**single pass**).

```c
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { PUSH, LOAD, STORE, ADD, SUB, MUL, LESS, JZ, JMP, CALL, RET, PRINT, HALT };

static const char *p;                       /* the source, moving forward */
static long code[1000];
static int n;                               /* instructions so far */
static struct { char name[16]; int at; } fns[16];
static int nfns;

static int emit(long x) { code[n] = x; return n++; }
static void skip(void) { while (isspace((unsigned char)*p)) p++; }
static int take(const char *s) {            /* consume s if it is next */
    skip();
    size_t len = strlen(s);
    if (strncmp(p, s, len) != 0) return 0;
    if (isalpha((unsigned char)s[0]) && isalnum((unsigned char)p[len])) return 0;
    p += len;
    return 1;
}
static void need(const char *s) {
    if (!take(s)) { printf("expected %s at: %.20s\n", s, p); exit(1); }
}
static void word(char *out) {
    int i = 0;
    for (skip(); isalnum((unsigned char)*p) && i < 15; p++) out[i++] = *p;
    out[i] = 0;
}

static void expr(int min) {
    skip();
    if (isdigit((unsigned char)*p)) {
        char *end;
        emit(PUSH); emit(strtol(p, &end, 10));
        p = end;
    } else if (take("(")) {
        expr(1); need(")");
    } else {
        char name[16];
        word(name);
        if (take("(")) {
            expr(1); need(")");
            for (int i = 0; i < nfns; i++)
                if (!strcmp(fns[i].name, name)) { emit(CALL); emit(fns[i].at); }
        } else { emit(LOAD); emit(name[0] - 'a'); }     /* variables: one letter */
    }
    for (;;) {
        skip();
        int prec = *p == '<' ? 1 : *p == '+' || *p == '-' ? 2 : *p == '*' ? 3 : 0;
        if (!prec || prec < min) return;
        char op = *p++;
        expr(prec + 1);
        emit(op == '<' ? LESS : op == '+' ? ADD : op == '-' ? SUB : MUL);
    }
}

static void block(void);
static void statement(void) {
    if (take("if")) {
        expr(1);
        emit(JZ); int hole = emit(0);       /* target unknown as yet */
        block();
        code[hole] = n;                     /* now we know: backpatching */
    } else if (take("while")) {
        int start = n;
        expr(1);
        emit(JZ); int hole = emit(0);
        block();
        emit(JMP); emit(start);
        code[hole] = n;
    } else if (take("print")) { expr(1); need(";"); emit(PRINT); }
    else if (take("return")) { expr(1); need(";"); emit(RET); }
    else if (take("fn")) {                  /* fn name(x) { ... } */
        char arg[16];
        emit(JMP); int hole = emit(0);      /* do not run into the body */
        fns[nfns].at = n;
        word(fns[nfns++].name);
        need("("); word(arg); need(")");
        emit(STORE); emit(arg[0] - 'a');
        block();
        emit(PUSH); emit(0); emit(RET);
        code[hole] = n;
    } else {
        char name[16];
        word(name); need("="); expr(1); need(";");
        emit(STORE); emit(name[0] - 'a');
    }
}
static void block(void) { need("{"); while (!take("}")) statement(); }

static void run(void) {
    long stack[1000], *sp = stack;          /* sp points at the next free slot */
    struct { long vars[26]; int back; } frames[200] = {0}, *f = frames;
    for (long *ip = code;;) {
        switch (*ip++) {
        case PUSH:  *sp++ = *ip++; break;
        case LOAD:  *sp++ = f->vars[*ip++]; break;
        case STORE: f->vars[*ip++] = *--sp; break;
        case ADD:   sp--; sp[-1] += *sp; break;
        case SUB:   sp--; sp[-1] -= *sp; break;
        case MUL:   sp--; sp[-1] *= *sp; break;
        case LESS:  sp--; sp[-1] = sp[-1] < *sp; break;
        case JMP:   ip = code + *ip; break;
        case JZ:    ip = *--sp ? ip + 1 : code + *ip; break;
        case CALL:  if (++f == frames + 200) { printf("stack overflow\n"); exit(1); }
                    f->back = ip + 1 - code; ip = code + *ip; break;
        case RET:   ip = code + f->back; f--; break;
        case PRINT: printf("%ld\n", *--sp); break;
        case HALT:  return;
        }
    }
}

int main(void) {
    p = "fn fib(n) { if n < 2 { return n; } return fib(n - 1) + fib(n - 2); }"
        "i = 0; s = 0;"
        "while i < 10 { i = i + 1; s = s + i * i; }"
        "print s; print fib(20);";
    while (skip(), *p) statement();
    emit(HALT);
    run();
    printf("%d numbers of bytecode\n", n);
}
```

```output
385
6765
76 numbers of bytecode
```

Read it slowly. In 130 lines there are a lexer, a Pratt parser, code generation with **backpatching** (jumps forward are filled in when the target is known), and a machine with a call stack. Everything larger is refinement.

## Making it faster

- **Dispatch.** The `switch` in the middle is one jump that has to predict every following instruction. **Computed goto** or **tail calls** give each instruction its own jump, and the predictor learns patterns.
- **Superinstructions**: merge frequent pairs into one.
- **Compact values.** Dynamic languages need a tag for each value. **NaN boxing** hides pointers and small integers in the unused bit patterns of NaN, so everything fits in 8 bytes. **Pointer tagging** uses the lowest bits, which are always zero in aligned addresses.
- **Inline caching.** `obj.x` needs a hash lookup. But at any one place in the code the objects usually have the same layout. Remember the layout and the position next to the instruction. If it matches the next time, no lookup is needed.
- **Hidden classes** (shapes): JavaScript engines give objects with the same fields, added in the same order, a shared layout, so that inline caches work.

If all that is not enough, compile the hot parts to machine code. That is the chapter on code generation.

## Closures in a VM

An inner function may use variables of an outer one that has already returned, so these cannot live on the stack. The compiler finds such captured variables and moves them to the heap. That is what an "upvalue" in Lua, or a "cell" in Python, is.

## Why a virtual machine at all?

- **Portability**: compile once, run wherever the VM exists.
- **Safety**: bytecode can be checked before running. The browser does so with WebAssembly, and the Linux kernel with eBPF.
- **Compactness and quick starts.**

(Do not mix this up with virtual machines that simulate entire computers.)

## Jargon you can now read

| Term | Meaning |
|---|---|
| Bytecode | Instructions for an imagined machine |
| Stack-based / register-based VM | Where intermediate results are kept |
| Dispatch loop | Fetch, decide, execute, in software |
| Backpatching | Filling in jump targets later |
| Inline cache | Remembering a lookup's result at its place in the code |
| Hidden class, shape | The shared layout of similar objects |
| NaN boxing | Packing any value into 64 bits |
| REPL | Read–eval–print loop |
| Bootstrapping | Writing a compiler in its own language |

## Exercises

1. Add `else`. Which jumps do you need?
2. Print the bytecode in a readable form (a **disassembler**).
3. `fib(300)` crashes our machine with "stack overflow", though 300 is small. Why, and is that right?
4. Functions here can take only one argument, and all variables in functions are local. Add a second argument, and then global variables.

<details><summary>Answers</summary>

1. After the `if` block, a JMP over the `else` block. The JZ must point to the beginning of the `else` block.
2. A loop over `code` with a table of names, and the information which instructions have an operand.
3. The depth reaches 300 frames, and we have 200. A clean message is right. A larger, growing stack is better.

</details>

## Going deeper

- *Crafting Interpreters*, part III, in which you build a complete VM in C.
- "The Implementation of Lua 5.0" (paper). A model of economy.
- *Writing an Interpreter in Go* and *Writing a Compiler in Go*, Thorsten Ball.
