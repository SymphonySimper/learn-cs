# Rust for people who know C

For a slower start, begin with [Rust, step by step](by-hand.md).

You have seen what C lets you do, and what it lets you do wrong. Rust is a language for the same jobs: no garbage collector, and full control over memory. The difference is that the compiler checks your program for you. It proves that there is no use after free, no double free, no data race and no null pointer. From here on, it is the main language of this book.

This part is a compact course. For a slower one, read *The Rust Programming Language*, which is free and excellent.

## First look

```rust
use std::collections::HashMap;

fn count_words(text: &str) -> HashMap<&str, usize> {
    let mut counts = HashMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
    }
    counts                                  // no semicolon: this is the result
}

fn main() {
    let counts = count_words("the cat and the dog and the bird");
    let mut sorted: Vec<_> = counts.into_iter().collect();
    sorted.sort_by_key(|&(word, n)| (std::cmp::Reverse(n), word));
    for (word, n) in sorted.iter().take(3) {
        println!("{word}: {n}");
    }
}
```

```output
the: 3
and: 2
bird: 1
```

Compare it with the hash table in C. There is no allocation to check, nothing to free, and it compiles to code of similar speed.

## The differences that matter first

**Immutable by default.** `let x = 5;` cannot be changed. `let mut x = 5;` can.

**Expressions.** `if`, `match` and blocks have values: `let sign = if x < 0 { -1 } else { 1 };`

**No silent conversions.** `let y: i64 = x as i64;` or better `i64::from(x)`, which exists only if nothing can be lost.

**Checked arithmetic and indices.** Overflow panics in debug builds. `v[10]` beyond the end panics instead of reading garbage. `v.get(10)` returns an `Option`.

**No null, no exceptions.** `Option<T>` and `Result<T, E>`.

**Methods and modules**, but no classes and no inheritance.

## Structs, enums, match

```rust
#[derive(Debug, Clone, PartialEq)]
enum Shape {
    Circle { radius: f64 },
    Rect { w: f64, h: f64 },
    Empty,
}

impl Shape {
    fn area(&self) -> f64 {
        match self {
            Shape::Circle { radius } => std::f64::consts::PI * radius * radius,
            Shape::Rect { w, h } => w * h,
            Shape::Empty => 0.0,
        }
    }
}

fn main() {
    let shapes = [Shape::Circle { radius: 1.0 }, Shape::Rect { w: 2.0, h: 3.0 }, Shape::Empty];
    let total: f64 = shapes.iter().map(Shape::area).sum();
    println!("{total:.2}");

    if let Some(Shape::Rect { w, .. }) = shapes.get(1) {
        println!("the second is a rectangle of width {w}");
    }
    println!("{:?}", shapes[2]);
}
```

```output
9.14
the second is a rectangle of width 2
Empty
```

An `enum` is the tagged union of C, made safe. If you add a variant, each `match` that does not handle it stops compiling, and shows you what to do next.

`#[derive(...)]` lets the compiler write obvious code: printing for debugging, copying, comparing, hashing.

## Strings and slices

| Type | What it is |
|---|---|
| `String` | owned, on the heap, can grow |
| `&str` | a borrowed view: pointer and length, always valid UTF-8 |
| `Vec<T>` | owned growing array |
| `&[T]` | a view of a run of items |
| `[T; 4]` | an array of fixed size |
| `Box<T>` | one value on the heap |

Functions should take `&str` and `&[T]`, which accept both. You cannot index a string by number, because of UTF-8: choose `.bytes()` or `.chars()` explicitly.

## Iterators

`iter()`, `map`, `filter`, `zip`, `enumerate`, `take_while`, `fold`, `sum`, `collect`. They are lazy, and after inlining the compiler produces the same loop that you would write by hand. The bounds checks disappear as well, since the iterator knows the length.

```rust
fn main() {
    let v = [3, 1, 4, 1, 5, 9, 2, 6];
    let odd_squares: Vec<i32> = v.iter().filter(|&&x| x % 2 == 1).map(|x| x * x).collect();
    println!("{odd_squares:?}");

    let rising = v.windows(2).filter(|w| w[0] < w[1]).count();
    println!("{rising} rises");

    let (small, large): (Vec<i32>, Vec<i32>) = v.iter().partition(|&&x| x < 4);
    println!("{small:?} {large:?}");
}
```

```output
[9, 1, 1, 25, 81]
4 rises
[3, 1, 1, 2] [4, 5, 9, 6]
```

## Cargo

```bash
cargo new hello && cd hello && cargo run
```

`cargo build --release` optimises (debug builds can be 10 to 100 times slower: never measure them). `cargo test` runs functions marked `#[test]`. `cargo clippy` gives very good advice, and `cargo fmt` formats. Libraries are **crates** from crates.io, listed in `Cargo.toml`. `Cargo.lock` records the exact versions.

A **module** (`mod`) groups code. Everything is private unless marked `pub`.

## The compiler as a teacher

Rust's error messages say what is wrong, where, why, and often how to repair it. `rustc --explain E0382` tells the whole story. In the first weeks you will argue with the borrow checker. That passes. It is right remarkably often, and each argument teaches something about your design.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Crate | A library or program, the unit of compiling |
| Panic | A controlled crash, for bugs |
| Slice | A view of part of a sequence |
| Pattern matching | Taking values apart by their form |
| Derive | Code generated for standard abilities |
| Turbofish | `::<T>`, giving a type explicitly |
| Rustacean | A Rust programmer |

## Exercises

1. Write `fn longest<'a>(words: &[&'a str]) -> Option<&'a str>`. Why `Option`? (The `'a` is explained in the next chapter.)
2. Model a traffic light as an enum with a method `next`.
3. Port the balanced brackets checker to Rust. What replaces the fixed array?
4. Why is `for i in 0..v.len() { sum += v[i] }` usually worse than `for x in &v { sum += x }`?

<details><summary>Answers</summary>

1. The list may be empty. `words.iter().copied().max_by_key(|w| w.len())`.
2. `match self { Red => Green, Green => Yellow, Yellow => Red }`.
3. A `Vec<char>` with `push` and `pop`. `pop` returns an `Option`, so the empty case handles itself.
4. It is longer, it can be wrong, and it has a bounds check at each access that the optimiser must first remove.

</details>

## Going deeper

- *The Rust Programming Language* ("the Book"), Klabnik, Nichols and Krycho. Free.
- *Rustlings*, small exercises in the terminal.
- *Programming Rust*, Blandy, Orendorff and Tindall. Ideal if you come from C or C++.
