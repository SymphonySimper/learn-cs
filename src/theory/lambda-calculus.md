# Lambda calculus

Turing's model of computing is a machine that changes memory. Church's has no memory, no state and no steps in time. It has only functions. It is the smallest programming language in the world, the ancestor of Lisp, Haskell and ML, and the reason anonymous functions are called *lambdas*.

## The entire language

An expression is one of three things:

| Form | Meaning | In JavaScript |
|---|---|---|
| `x` | a variable | `x` |
| `λx. e` | a function with parameter x and body e | `x => e` |
| `f a` | apply f to a | `f(a)` |

And there is one rule for computing, **beta reduction**: to apply a function, put the argument in place of the parameter.

```text
(λx. x x) y   ->   y y
(λx. λy. x) a b   ->   (λy. a) b   ->   a
```

That is all. No numbers, no booleans, no loops.

A function with two parameters is a function that returns a function: `λx. λy. …`. This is called **currying**, after Haskell Curry.

The only pitfall is names. In `(λx. λy. x) y`, putting y in place of x carelessly gives `λy. y`, which means something else: the free y got **captured**. So first rename the bound variable: `(λx. λz. x) y → λz. y`. Renaming is harmless and called **alpha conversion**. Macro systems have precisely this problem, and "hygienic" macros solve it.

## Building everything from nothing

Data can be represented by *what you do with it*.

**Booleans** choose one of two things:

```text
true  = λa. λb. a
false = λa. λb. b
if c then x else y  =  c x y
```

**Numbers** say how often to apply something: `2 = λf. λx. f (f x)`. Then adding m and n means applying f n times, and then m times more.

**Pairs** hold two values until someone asks: `pair = λa. λb. λs. s a b`, `first = λp. p true`.

It runs, in any language with first-class functions:

```python
TRUE  = lambda a: lambda b: a
FALSE = lambda a: lambda b: b
AND   = lambda p: lambda q: p(q)(FALSE)

ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
ADD  = lambda m: lambda n: lambda f: lambda x: m(f)(n(f)(x))
MUL  = lambda m: lambda n: lambda f: m(n(f))

PAIR  = lambda a: lambda b: lambda s: s(a)(b)
FIRST = lambda p: p(TRUE)

to_int  = lambda n: n(lambda k: k + 1)(0)
to_bool = lambda b: b(True)(False)

two = SUCC(SUCC(ZERO))
three = SUCC(two)
print(to_int(ADD(two)(three)), to_int(MUL(two)(three)), to_int(three(two)))
print(to_bool(AND(TRUE)(FALSE)), to_int(FIRST(PAIR(three)(two))))
```

```output
5 6 8
False 3
```

(`three(two)` applies "doubling" three times and gives 2³. Exponentiation is just application.)

## Recursion without names

A function here has no name, so how can it call itself? Look at

```text
(λx. x x)(λx. x x)   ->   (λx. x x)(λx. x x)   ->   ...
```

It reduces to itself for ever. That is a loop. With a little more, it does something useful at each turn. The **Y combinator** gives a function *itself* as an argument:

```text
Y = λf. (λx. f (x x)) (λx. f (x x))        Y g = g (Y g)
```

In languages that evaluate arguments first, it needs a small delay (this version is called Z):

```python
Y = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))
fact = Y(lambda self: lambda n: 1 if n == 0 else n * self(n - 1))
print(fact(10))
```

```output
3628800
```

`Y g` is a **fixed point** of g: a value that g maps to itself. The theory uses fixed points to say what recursive definitions *mean*. The startup accelerator took its name from it.

So the lambda calculus is Turing-complete.

## Order of evaluation

If an expression can be reduced in several places, does the order matter? The **Church–Rosser theorem**: if two orders both end, they end with the *same* result. But some orders may not end where others do. Take `(λx. 5) loop`:

- **Call by value** (C, Java, Python, Rust): evaluate arguments first. It loops for ever.
- **Call by name**: put the argument in as it is. The result is 5.
- **Call by need** (**lazy**, Haskell): like by name, but compute the argument at most once, and remember it.

Lazy evaluation allows infinite lists, and lets you define your own control structures. Its price is that it is hard to foresee when work happens and how much memory waiting expressions (**thunks**) take.

Since reductions do not depend on each other, pure functions can be evaluated in parallel. This is the theoretical root of all the praise for functional programming.

## Adding types

In the untyped calculus you can write nonsense such as `x x`. The **simply typed lambda calculus** gives each expression a type: if f : A → B and a : A, then f a : B. With it, every program *ends*, and self-application is impossible. So it is no longer Turing-complete. Practical languages add recursion back in as a special construct.

From here, a ladder leads up to real languages: with generics you have **System F**, the core of Haskell and ML. With types that may depend on values, you arrive at proof assistants such as Lean and Rocq (formerly Coq).

## Propositions as types

Here is one of the most beautiful discoveries in the field, the **Curry–Howard correspondence**. Compare:

- *Logic:* from "A implies B" and "A", conclude B.
- *Types:* from f : A → B and a : A, get f a : B.

It is the same rule. **A type is a statement, and a program of that type is its proof.**

| Logic | Types |
|---|---|
| A implies B | function A → B |
| A and B | pair (A, B) |
| A or B | either A or B, an enum |
| true | the type with one value, `()` |
| false | the type without values, Rust's `!` |

A function `(A, B) -> A` proves that "A and B" implies A. Checking a proof is type checking. Lean and Rocq rest on this, and mathematicians use them now to check difficult proofs.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Lambda, anonymous function | A function without a name |
| Beta reduction | Replacing a parameter by an argument |
| Free / bound variable | From outside / belonging to the function |
| Currying | One argument at a time |
| Closure | A function together with the outer variables it uses |
| Combinator | A function without free variables |
| Fixed point | x with f(x) = x |
| Strict / lazy | Arguments computed first / only when needed |
| Thunk | A computation that waits |
| Curry–Howard | Types are propositions, programs are proofs |

## Exercises

1. Reduce `(λx. λy. y x) a (λz. z)`.
2. Define `not` and `or` for these booleans.
3. Why does the original Y combinator loop for ever in Python?
4. Which logical statement does a function `f<A, B>(x: Result<A, B>) -> Result<B, A>` prove?

<details><summary>Answers</summary>

1. `(λy. y a)(λz. z)` → `(λz. z) a` → `a`.
2. `not = λp. p false true` and `or = λp. λq. p true q`.
3. Python evaluates the argument `x(x)` before calling f, and this calls itself without end. The `lambda v:` delays it.
4. "A or B" implies "B or A".

</details>

## Going deeper

- *An Introduction to Functional Programming Through Lambda Calculus*, Greg Michaelson.
- "Propositions as Types", Philip Wadler (paper and talk).
- *Types and Programming Languages*, Benjamin Pierce. The standard work.
