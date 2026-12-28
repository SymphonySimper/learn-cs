# Compilers: intermediate representation and optimisation

You write clear code and the compiler makes it fast. How much may you rely on it? This chapter shows what it does, what it cannot do, and why.

## Structure of a compiler

```text
 C, C++, Rust, Swift  --front ends-->   IR   --back ends-->  x86, ARM, RISC-V, wasm
                                        |  ^
                                        +--+ optimisation passes
```

The **front end** parses and checks types. The **intermediate representation** (IR) is a simple language that belongs to no particular source or machine. The **back end** produces machine code. So m languages and n machines need m + n parts, not m × n. **LLVM** is the best-known shared middle and back end. GCC has its own.

## SSA

Most IRs use **static single assignment**: each variable is assigned exactly once. A new value gets a new name:

```text
x = 1              x1 = 1
x = x + y          x2 = x1 + y1
z = x * 2          z1 = x2 * 2
```

Now "which value of x is meant here?" is answered by the name. If two branches meet, a **phi** function chooses according to where one came from: `x3 = phi(x1, x2)`.

Code is divided into **basic blocks**, runs without jumps into or out of the middle. Joined by arrows, they form the **control-flow graph** (CFG). Loops are cycles in it.

(SSA is functional programming in disguise: nothing is ever changed, and a block is a function whose parameters are the phis.)

## The important optimisations

**Constant folding and propagation.** `int day = 24 * 60 * 60;` is computed at compile time, and used wherever `day` occurs.

**Dead code elimination.** What nobody uses is removed. (That is why naive benchmarks measure nothing.)

**Common subexpression elimination.** Compute `a[i].x` once, not three times.

**Inlining.** Replace a call by the body. The most important one, not because calls are expensive, but because it *opens the view* for all the others. Zero-cost abstractions in Rust and C++ depend on it.

**Loop optimisations.**
- *Loop-invariant code motion*: move what does not change out of the loop.
- *Strength reduction*: replace `i * 8` by adding 8 each time.
- *Unrolling*: do 4 rounds per jump.
- *Vectorisation*: use SIMD instructions.
- *Interchange, tiling*: go through memory in a better order (rarely done automatically).

**Scalar replacement and escape analysis.** Keep fields of a struct in registers. Do not allocate objects that never leave.

**Tail call elimination.** A call at the end becomes a jump.

**Peephole**: replace short sequences of instructions by better ones: `x * 8` → `x << 3`.

A little optimiser fits on a page. It folds constants, removes duplicates and drops dead code from a straight list of instructions in SSA form:

```python
import operator
OPS = {"+": operator.add, "*": operator.mul}

def optimise(code, result):
    value, seen, out = {}, {}, []      # what is known, what was computed
    resolve = lambda x: value.get(x, x)
    for name, op, a, b in code:
        a, b = resolve(a), resolve(b)
        if op == "=":
            value[name] = a
        elif isinstance(a, int) and isinstance(b, int):
            value[name] = OPS[op](a, b)                       # folding
        elif (op, b) in (("*", 1), ("+", 0)):
            value[name] = a                                   # algebra
        else:
            key = (op, *sorted((a, b), key=str))              # a+b is b+a
            if key in seen:
                value[name] = seen[key]                       # common expression
            else:
                seen[key] = name
                out.append((name, op, a, b))
    needed, kept = {resolve(result)}, []
    for ins in reversed(out):                                 # dead code
        if ins[0] in needed:
            needed |= {ins[2], ins[3]}
            kept.append(ins)
    return kept[::-1], resolve(result)

code = [("a", "=", 2, None), ("b", "*", "a", 30), ("c", "+", "x", "b"),
        ("d", "+", "b", "x"), ("e", "*", "c", "d"), ("f", "*", "y", 7),
        ("g", "*", "e", 1)]
new, result = optimise(code, "g")
for name, op, a, b in new: print(f"{name} = {a} {op} {b}")
print("result:", result)
```

```output
c = x + 60
e = c * c
result: e
```

Seven instructions became two. Each step made the next one possible. That is why the *order* of passes matters, and why compilers repeat them.

## Why it cannot always help you

**The as-if rule**: the compiler may do anything as long as the observable behaviour stays the same. Whatever it cannot *prove* unchanged, it leaves alone.

- **Aliasing.** `*a += *c; *b += *c;`: do a and c overlap? If so, `*c` must be read again. `restrict` in C, and Rust's `&mut`, give the missing promise.
- **Calls into the unknown** may change any global variable.
- **Floating point** may not be regrouped.
- **Your data layout stays.** It will not turn a list into an array, nor AoS into SoA.
- **Your algorithm stays.** Quadratic remains quadratic.

So: write clear code and trust it with the small things (shifts, temporary variables, small functions). Do the large things yourself (algorithm, memory layout, avoiding allocation).

## How analyses work

Most questions ("is this variable used later?", "is this pointer possibly null?") are **data-flow analyses**. Each block has a fact at its start and end. Compute the end from the start, pass it along the arrows, and where paths meet, combine. Repeat until nothing changes, a **fixed point**. Since the facts form a lattice and move in one direction only, it must end. The borrow checker in Rust and the null checks in TypeScript and Kotlin are such analyses.

**Liveness** (which values are still needed?) runs backwards, and leads to the next chapter: assigning registers.

## Levels and profiles

`-O0` does nothing, which is good for debugging. `-O1` does the cheap ones. `-O2` is the standard. `-O3` does more inlining and vectorising, and is sometimes slower because the code gets larger. `-Os` keeps the code small.

**Profile-guided optimisation** (PGO) runs the program first and records which branches and functions are hot. Then it compiles again with that knowledge. Gains of 10–30% are usual for large programs such as browsers and compilers.

## Jargon you can now read

| Term | Meaning |
|---|---|
| IR | Intermediate representation |
| SSA, phi | One assignment per name; choice at a meeting point |
| Basic block, CFG | A straight run of code; the graph of them |
| Pass | One walk over the program that changes or analyses it |
| LICM, CSE, DCE | Loop-invariant code motion, common subexpressions, dead code |
| As-if rule | Anything goes if nobody can tell |
| PGO, LTO | Guided by a profile; across files at link time |
| Zero-cost abstraction | As fast as if written by hand |
| Superoptimiser | Searches for the provably best short code |

## Exercises

1. What remains of `int f(int x) { int y = x * 0 + 3; if (y > 5) return g(x); return y * y; }`?
2. Why does the compiler not move `strlen(s)` out of `for (i = 0; i < strlen(s); i++) s[i] = 'x';`?
3. Compile the sum loop from the assembly chapter with `-O3` in Compiler Explorer. Find the vector instructions and the clean-up loop.

<details><summary>Answers</summary>

1. `return 9;`
2. The loop writes to `s` and might put a zero there, changing the length. (It cannot here, but proving that takes more than many compilers do.)

</details>

## Going deeper

- *Engineering a Compiler*, Cooper and Torczon.
- LLVM's tutorial *Kaleidoscope*: your own language with an LLVM back end.
- Matt Godbolt's talk "What Has My Compiler Done for Me Lately?"
