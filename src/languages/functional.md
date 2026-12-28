# Functional programming

Functional programming (FP) takes one idea seriously: a program is made of functions as in mathematics. Same input, same output, nothing else happens. What sounds like a restriction makes code easy to test, to understand, and to run in parallel. Most of its inventions have moved into mainstream languages.

## Purity

A **pure** function depends only on its arguments, and its only effect is its result. Reading the clock, printing, changing a global or throwing an exception are **side effects**.

What you gain:

- **Tests** without setup: call it, compare the result.
- **Referential transparency**: you may replace a call by its value. So refactoring and caching are safe.
- **Parallelism** without locks: nobody changes anything.
- **Local reasoning**: to understand it, read only it.

A program without effects would be useless, of course. The aim is to push effects to the edge, and keep the core pure.

## Immutability

Do not change values. Make new ones. That sounds slow, but **persistent data structures** share all unchanged parts (see trees), so a "copy" of a million entries costs a few small nodes.

If nothing changes, you can keep old versions (undo is free), compare by address ("same pointer, same value": React's trick), and hand data to other threads.

## Functions as values

A **higher-order function** takes or returns functions. Three of them replace most loops:

```python
from functools import reduce

words = ["to", "be", "or", "not", "to", "be"]

print(list(map(len, words)))                       # transform each
print(list(filter(lambda w: len(w) > 2, words)))   # keep some
print(reduce(lambda acc, w: acc + len(w), words, 0))   # combine all ("fold")

def compose(*fs):
    return lambda x: reduce(lambda acc, f: f(acc), fs, x)

slug = compose(str.strip, str.lower, lambda s: s.replace(" ", "-"))
print(slug("  Hello Functional World "))

def counter():
    n = 0
    def step():
        nonlocal n
        n += 1
        return n
    return step

c = counter()
print(c(), c(), counter()())
```

```output
[2, 2, 2, 3, 2, 2]
['not']
13
hello-functional-world
1 2 1
```

`counter` shows a **closure**: a function that carries along the variables of the place where it was made. In the machine, it is a pair of a code pointer and a small struct with the captured variables. An object with one method and a closure are the same thing. "Closures are a poor man's objects, and objects are a poor man's closures."

**Fold** is the most general: `map` and `filter` can be written with it. If the operation is associative, the fold can be done in parallel, which is MapReduce.

## Algebraic data types and pattern matching

**Product types** hold this *and* that, and **sum types** this *or* that. Together they describe exactly the states that make sense:

```rust,ignore
enum Payment {
    Cash,
    Card { number: String, expiry: Date },
    Transfer(Iban),
}
```

A card without a number cannot be expressed. This is **making illegal states unrepresentable**, perhaps the most useful habit you can take from FP.

**Pattern matching** takes them apart, and the compiler complains if you forget a case.

**No null.** A value that may be missing has the type `Option<T>`, either `Some(x)` or `None`, and you cannot use it without checking. Tony Hoare, who introduced null references in 1965, called them his "billion-dollar mistake".

**Errors as values.** `Result<T, E>`, either `Ok` or `Err`. The signature says that something can fail, and ignoring it is visible.

## Monads, without mystery

Suppose that each of three steps can fail:

```text
user = find_user(id)          -> maybe nothing
team = find_team(user)        -> maybe nothing
lead = find_lead(team)        -> maybe nothing
```

You would write three nested checks. The pattern is always the same: *if there is a value, go on with it; otherwise stop.* Put it in a function:

```python
def bind(value, f):
    return None if value is None else f(value)

users = {1: "ann"}
teams = {"ann": "core"}
leads = {"core": "eve"}

print(bind(bind(bind(1, users.get), teams.get), leads.get))
print(bind(bind(bind(2, users.get), teams.get), leads.get))
```

```output
eve
None
```

A **monad** is a type with such a `bind` (also `and_then`, `flatMap`, `>>=`) and a way to put in a plain value, following a few laws. The type decides what "and then" means:

| Type | "and then" means |
|---|---|
| Option | …if there was something |
| Result | …if it did not fail |
| List | …for each item, and flatten |
| Future, Promise | …when it has arrived |
| State, IO (Haskell) | …with the state passed along; …in this order |

`async`/`await` and Rust's `?` are special syntax for particular monads. You have been using them for years.

A **functor** is simpler: something you can `map` over. A **monoid** is an associative operation with a neutral element: (+, 0), (×, 1), (concat, ""). It is what a parallel fold needs.

## Laziness

Compute only what is needed. In Haskell everything is lazy. Elsewhere there are generators and iterators, which allow endless sequences and avoid temporary lists:

```python
from itertools import count, islice, takewhile

def primes():
    found = []
    for n in count(2):
        if all(n % p for p in takewhile(lambda p: p * p <= n, found)):
            found.append(n)
            yield n

print(list(islice(primes(), 10)))
```

```output
[2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
```

## Its limits

- Some algorithms *are* about changing things in place: sorting, matrices, hash tables. FP versions are often slower by a constant or a factor of log n.
- Long chains of clever combinators can be as hard to read as tangled loops.
- Programs that are mainly effects gain less.

A common middle way: use mutation freely *inside* a function, as long as nobody outside can notice.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Pure | Without side effects |
| Referentially transparent | A call can be replaced by its value |
| Higher-order function | Takes or returns functions |
| Fold, reduce | Combine a sequence into one value |
| ADT | Algebraic data type (elsewhere: abstract data type) |
| Exhaustive match | All cases are covered |
| Functor, monad, monoid | Can be mapped; can be chained; can be combined |
| Point-free | Written without naming the arguments |
| Partial application | Fixing some arguments, getting a function of the rest |

## Exercises

1. Write `map` and `filter` using only `reduce`.
2. Which are pure? `len`, `print`, `random()`, `sorted(list)`, `list.sort()`.
3. A form has the fields `is_company`, `company_name` and `birth_date`, and companies have no birth date. Model it with a sum type.
4. Is (max, −∞) a monoid? Is (average) one? What does this say about computing in parallel?

<details><summary>Answers</summary>

1. `reduce(lambda a, x: a + [f(x)], xs, [])` and `reduce(lambda a, x: a + [x] if p(x) else a, xs, [])`.
2. `len` and `sorted`.
3. `enum Customer { Company { name }, Person { birth_date } }`.
4. Yes. No: an average of averages is wrong. Carry (sum, count) instead, which is a monoid, and divide at the end.

</details>

## Going deeper

- *Learn You a Haskell for Great Good!*, Miran Lipovača. Free online.
- *Grokking Simplicity*, Eric Normand. The gentlest book on thinking functionally.
- "Why Functional Programming Matters", John Hughes (paper).
