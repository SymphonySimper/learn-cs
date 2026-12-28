# Type systems

A **type** says which values something can have, and what you may do with them. A **type checker** is a small theorem prover that runs each time you save. Languages differ enormously in how much they can prove, and how much you must write down for it.

## Static or dynamic

| | Static | Dynamic |
|---|---|---|
| Types belong to | variables and expressions | values |
| Checked | before running | at each operation |
| Mistakes show up | in the editor | when that line runs |
| Examples | C, Rust, Java, Haskell | Python, JavaScript, Ruby |

In the machine: static types vanish after compiling. In a dynamic language, each value carries a tag, and `a + b` checks the tags every time.

"Strong" and "weak" have no agreed meaning. Usually "weak" means that the language converts silently (`"3" * 2` is 6 in JavaScript) or lets you reinterpret memory (C).

**Gradual typing** adds types to a dynamic language bit by bit: TypeScript, Python with hints. Where a part is untyped (`any`), nothing is checked.

What do static types cost and give? They reject some correct programs (they must, says Rice's theorem), and you have to write more. In return they catch whole classes of errors, document interfaces that cannot go out of date, and give editors completion and safe renaming. The larger the program and the team, the more this pays.

## Inference

You need not write everything down. In `let v = vec![1, 2]; let n = v.len();`, the compiler knows the types.

**Hindley–Milner** inference (ML, Haskell) can work out the types of whole programs without a single annotation. It gives unknowns names and collects equations: for `f(x) = x + 1`, `x + 1` requires x to be a number, so f : int → int. Solving the equations is called **unification**. In code it is a union–find with a little structure:

```python
class Var:
    def __init__(self, name): self.name, self.ref = name, None

def find(t):
    while isinstance(t, Var) and t.ref: t = t.ref
    return t

def unify(a, b):
    a, b = find(a), find(b)
    if a is b: return
    if isinstance(a, Var): a.ref = b; return
    if isinstance(b, Var): b.ref = a; return
    if a[0] != b[0] or len(a) != len(b): raise TypeError(f"{show(a)} is not {show(b)}")
    for x, y in zip(a[1:], b[1:]): unify(x, y)

def show(t):
    t = find(t)
    if isinstance(t, Var): return t.name
    if t[0] == "fn": return f"({show(t[1])} -> {show(t[2])})"
    return t[0]

names = iter("abcdefgh")
INT, BOOL = ("int",), ("bool",)

def infer(e, env):
    kind = e[0]
    if kind == "num": return INT
    if kind == "var": return env[e[1]]
    if kind == "add":
        unify(infer(e[1], env), INT); unify(infer(e[2], env), INT)
        return INT
    if kind == "fun":
        arg = Var(next(names))
        return ("fn", arg, infer(e[2], {**env, e[1]: arg}))
    if kind == "call":
        f, x, result = infer(e[1], env), infer(e[2], env), Var(next(names))
        unify(f, ("fn", x, result))
        return result

x, f = ("var", "x"), ("var", "f")
print(show(infer(("fun", "x", ("add", x, ("num", 1))), {})))
print(show(infer(("fun", "f", ("fun", "x", ("call", f, ("call", f, x)))), {})))
try:
    infer(("add", ("num", 1), ("fun", "x", x)), {})
except TypeError as e:
    print("error:", e)
```

```output
(int -> int)
((e -> e) -> (e -> e))
error: (f -> f) is not int
```

The second result says: "apply twice" needs a function from some type to the *same* type. The machine found that out by itself.

Rust and Swift infer within a function only, and want signatures at its border. This gives better messages, and the signature becomes a contract.

## Polymorphism: one name, many types

**Parametric** (generics): the same code for all types. `fn first<T>(v: &[T]) -> &T`. It cannot do anything specific with a T, and so its type alone tells much about it: a function `T -> T` for *every* T can only return its argument.

**Ad hoc** (overloading, traits, type classes): different code for each type, under one name. `a + b` for ints and floats.

**Subtyping**: a Dog where an Animal is expected.

Two ways to compile generics:

| | Monomorphisation | Erasure |
|---|---|---|
| How | a copy of the code for each type | one copy that works with pointers |
| Languages | Rust, C++ | Java, partly Go |
| Speed | fastest, can be inlined | indirect |
| Cost | larger programs, slow builds | boxing of small values |

## Variance

If Dog is a subtype of Animal, is `List<Dog>` a subtype of `List<Animal>`? If you only *read*, yes (**covariant**). If you may also *write*, no: somebody could put a Cat into your list of dogs. For function *arguments* the direction flips (**contravariant**): where a function on Dogs is needed, one that takes any Animal will do.

Java made arrays covariant although they can be written, and so has to check each write at run time.

## Nominal and structural

In **nominal** systems (Java, Rust), a type is what its name says. Two structs with the same fields are different types. In **structural** ones (TypeScript, Go's interfaces), it is whatever has the right shape.

Nominal typing lets you separate things that look the same. `UserId` and `OrderId` may both be integers, but mixing them up should be an error. Wrapping a type for this purpose is the **newtype** pattern. NASA lost the Mars Climate Orbiter in 1999 because one program produced pound-force seconds and the other expected newton-seconds. Types could have told them.

## Stronger types

- **Refinement types**: "an integer between 0 and 100".
- **Linear and affine types**: used exactly once, or at most once. Rust's ownership is affine. So "file closed twice" does not compile.
- **Dependent types**: types that contain values. "A vector of length n + m." Such systems can state and prove any property (Lean, Rocq, Idris). Checking stays automatic, and finding the proofs is work.
- **Effect systems**: the type says what a function *does* (I/O, exceptions, async).

**Parse, don't validate**: check input once, at the edge, and turn it into a type that can only exist if the check passed: `Email`, not `String`. Afterwards nobody needs to check again.

## Soundness

A type system is **sound** if a program that passes never does what the types forbid. "Well-typed programs cannot go wrong", as Robin Milner put it. TypeScript is unsound on purpose, for the sake of convenience. C is unsound by its casts. Safe Rust, Java and Haskell aim to be sound (with some known holes).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Type inference | The compiler works out types |
| Unification | Solving equations between types |
| Generics, parametric polymorphism | Code for any type |
| Monomorphisation | A copy per type |
| Type erasure | Types forgotten at run time |
| Boxing | Putting a small value into a heap object |
| Covariant, contravariant, invariant | Subtyping goes along, turns round, is lost |
| Newtype | A distinct type around an existing one |
| Soundness | The checker's promises hold |
| Top / bottom type | Contains everything (`unknown`); contains nothing (`never`, `!`) |

## Exercises

1. What can a function of type `<T>(list: T[]) => T[]`, for all T, do?
2. Which type does inference find for `λf. λg. λx. f (g x)`?
3. A function takes `(width: float, height: float, x: float, y: float)`. Which mistakes can happen, and how do types prevent them?
4. Why is `any` in TypeScript contagious, and how does `unknown` differ?

<details><summary>Answers</summary>

1. Reorder, repeat and drop items. It cannot invent or change any, because it knows nothing about T.
2. (b → c) → (a → b) → a → c: composition.
3. Mixing up the arguments. Use the types `Size` and `Point`.
4. Everything computed from `any` is `any`, so checks disappear downstream. `unknown` accepts every value too, but you must check it before using it.

</details>

## Going deeper

- *Types and Programming Languages*, Benjamin Pierce.
- "Parse, don't validate", Alexis King (blog).
- *Programming with Types*, Vlad Riscutia, for practice.
