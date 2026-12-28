# Category theory for programmers

"A monad is just a monoid in the category of endofunctors, what's the problem?" The best-known joke in programming. This chapter gets you to the point where you understand it, and more importantly: where you see which idea is useful behind these words, and which you may ignore.

It's the most abstract chapter in the book. You can write good programs all your life without it. But the *patterns* in it are in every modern language, under other names.

## What it's about

Most of mathematics looks *into* things: a set has elements, a group has an operation. Category theory looks only at the **arrows between** things, and how they are put together.

A **category** is:

- **objects** (think: types),
- **arrows** between them (think: functions),
- **composition**: from \\( f: A \to B \\) and \\( g: B \to C \\) you get \\( g \circ f: A \to C \\),
- an arrow for each object that does nothing (**identity**),

with two rules: composition is associative, and identity changes nothing. That's all.

Pipelines, middleware, git histories, matrices (sizes as objects, matrices as arrows) are categories too. The benefit of abstraction: if you know something about *all* categories, you know it about each of these.

## Monoid: things that can be put together

A **monoid** is a type with an operation that's associative, and a neutral element.

| Type | Operation | Neutral |
|---|---|---|
| numbers | + | 0 |
| numbers | max | −∞ |
| text, lists | append | empty |
| bool | and | true |
| functions A → A | one after the other | identity |

This is truly useful: **associative means parallelisable.** `(a·b)·(c·d)`: divide, calculate, join. That's why `reduce` works in MapReduce, why Spark can add up locally first, and why segment trees do any query. (The parts must be joined in their original *order*. If they arrive in any order, as in Spark's `reduce`, the operation must also be **commutative**: a·b = b·a.) And if several values each form a monoid, so does the tuple. The *average* isn't one, but (sum, count) is.

```python
from functools import reduce

class Monoid:
    def __init__(self, zero, join): self.zero, self.join = zero, join
    def fold(self, xs): return reduce(self.join, xs, self.zero)
def both(*ms): return Monoid(tuple(m.zero for m in ms), lambda a, b: tuple(m.join(x, y) for m, x, y in zip(ms, a, b)))

add, biggest, least = Monoid(0, lambda a, b: a + b), Monoid(float("-inf"), max), Monoid(float("inf"), min)
stats = both(add, add, biggest, least)                      # sum, count, max, min in ONE pass
data = [3, 8, 1, 9, 4, 6]
prepared = [(x, 1, x, x) for x in data]
whole = stats.fold(prepared)
in_parts = stats.join(stats.fold(prepared[:2]), stats.fold(prepared[2:]))      # two machines
print(whole, whole == in_parts, "average", round(whole[0] / whole[1], 2))
```

```output
(31, 6, 9, 1) True average 5.17
```

## Functor: works inside a container

`map`. You have a function \\( A \to B \\), and get one that works on *containers*: \\( F[A] \to F[B] \\). For lists, `Option`, `Result`, futures, functions.

Two laws: `map(identity)` does nothing, and `map(f)` then `map(g)` is the same as `map(g ∘ f)`. The second is an *optimisation*: two passes become one. The compiler may do this, since the law holds.

An arrow from one category to another that preserves structure: that is a **functor**. If it leads from types to types, it's an *endofunctor*.

## Monad: chaining with something extra

The problem: functions that return *more* than a value.

- `parse: Text → Option<Number>` (may fail)
- `children: Person → List<Person>` (several)
- `load: Id → Future<User>` (later)

They don't compose: the first returns an `Option<Number>`, the next wants a `Number`. `map` makes `Option<Option<...>>` out of it. What's missing is **flattening**. `map` + flatten is called `and_then` in Rust, `flatMap` in Scala, `then` in JavaScript promises, `>>=` in Haskell.

A **monad** is a container type with

- `unit`: \\( A \to M[A] \\) (put in: `Some(x)`, `[x]`),
- `bind`: \\( M[A] \to (A \to M[B]) \to M[B] \\),

so that chaining behaves sensibly (associative, `unit` changes nothing).

```rust
trait Monad: Sized {                                     // for one type each, without the full generality
    type Item;
    fn unit(x: Self::Item) -> Self;
    fn bind(self, f: impl Fn(Self::Item) -> Self) -> Self;
}
impl Monad for Option<i32> {
    type Item = i32;
    fn unit(x: i32) -> Self { Some(x) }
    fn bind(self, f: impl Fn(i32) -> Self) -> Self { match self { Some(x) => f(x), None => None } }
}
impl Monad for Vec<i32> {
    type Item = i32;
    fn unit(x: i32) -> Self { vec![x] }
    fn bind(self, f: impl Fn(i32) -> Self) -> Self { self.into_iter().flat_map(f).collect() }
}
#[derive(Debug, PartialEq, Clone)]
struct Logged(i32, Vec<String>);                          // a value plus a log
impl Monad for Logged {
    type Item = i32;
    fn unit(x: i32) -> Self { Logged(x, vec![]) }
    fn bind(self, f: impl Fn(i32) -> Self) -> Self {
        let Logged(y, more) = f(self.0);
        Logged(y, self.1.into_iter().chain(more).collect())
    }
}

fn laws<M: Monad<Item = i32> + PartialEq + Clone>(m: M, f: impl Fn(i32) -> M + Copy, g: impl Fn(i32) -> M + Copy) -> bool {
    M::unit(5).bind(f) == f(5)
        && m.clone().bind(M::unit) == m
        && m.clone().bind(f).bind(g) == m.bind(|x| f(x).bind(g))
}

fn main() {
    let half = |x: i32| if x % 2 == 0 { Some(x / 2) } else { None };
    println!("{:?} {:?}", Some(12).bind(half).bind(half), Some(12).bind(half).bind(half).bind(half));
    println!("{:?}", vec![1, 2].bind(|x| vec![x, x * 10]).bind(|x| vec![x, -x]));
    let step = |x: i32| Logged(x * 2, vec![format!("doubled {x}")]);
    println!("{:?}", Logged::unit(3).bind(step).bind(step));
    println!("laws: {} {} {}", laws(Some(8), half, half), laws(vec![1, 2, 3], |x| vec![x, x + 1], |x| vec![x * 2]), laws(Logged(1, vec!["start".into()]), step, step));
}
```

```output
Some(3) None
[1, -1, 10, -10, 2, -2, 20, -20]
Logged(12, ["doubled 3", "doubled 6"])
laws: true true true
```

The same pattern appears three times: *what happens between the steps*? With `Option`, you stop if there is nothing. With `Vec`, you do it for all. With `Logged`, you collect the messages. The `?` in Rust and `await` everywhere are **syntax for monads**. You've been using them for a long time.

In Haskell, input and output is a monad too, so that a language of pure functions can have an order of effects.

Now the joke: endofunctors (types → types) can themselves be put together, `Option<Option<_>>`. A monoid there needs an operation "two become one" (flatten: `Option<Option<A>>` → `Option<A>`) and a neutral element (`unit`). That *is* a monad. And there really is no problem.

## A few more words

- **Product and sum**: struct (both) and enum (either–or). Defined only by arrows, they're mirror images of one another (**duality**: turn all arrows round). Therefore "algebraic data types".
- **Applicative**: between functor and monad: combine *independent* steps. Since they don't depend on each other, they may run in parallel, and collect *all* errors instead of only the first.
- **Natural transformation**: from one container to another without looking at the contents: `Option → Vec`, `list.first()`.
- **Isomorphism**: you can go there and back without loss. `(A, B) → C` ≅ `A → (B → C)` is **currying**.
- **Yoneda lemma**: a thing is completely determined by its relationships to all others. Programmers would say: an object *is* its interface.

## Is it good for anything?

Honestly, you will rarely use it directly. Indirectly:

- **Laws as test ideas**: `map` twice = once; joining is associative. Ideal for [property-based tests](../engineering/testing.md).
- **Design**: if your thing is a monoid, it can be distributed, cached and calculated incrementally. Ask: is there a neutral element? Is it associative?
- **Words** for reading functional libraries.

Where it breaks: abstraction for its own sake. A team in which one person knows what a "Kleisli arrow" is has a problem, not an architecture. Nobody needs the word monad to use `?`.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Category, morphism | Objects with arrows; an arrow |
| Monoid, semigroup | Associative with neutral element; without |
| Functor | Has a lawful `map` |
| Applicative | Combines independent steps |
| Monad | Has a lawful `and_then` |
| Bind, flatMap, `>>=` | Names for the chaining |
| Endofunctor | From types to types |
| ADT: product, sum | And; or |
| Isomorphic | Convertible without loss |
| Higher-kinded type | Parameter that is itself a container (`F<_>`) |
| Do-notation | Syntax for chaining |

## Exercises

1. Which are monoids: subtraction; union of sets; merging dictionaries with "last one wins"; median?
2. Write `map` using only `unit` and `bind`.
3. Why can `Promise.all` be faster than a series of `await`s, and what is it called here?

<details><summary>Answers</summary>

1. No (not associative); yes (empty set); yes (empty dictionary; order matters, but that's allowed); no.
2. `m.bind(|x| unit(f(x)))`.
3. The steps are independent: applicative rather than monadic.

</details>

## Going deeper

- *Category Theory for Programmers*, Bartosz Milewski. Free online, plus videos.
- "Monoids: Theme and Variations", Brent Yorgey.
- *Functional Programming in Scala*, Chiusano and Bjarnason: discovers all of it by exercises.
