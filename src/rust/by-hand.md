# Rust, step by step

You know C now, with its boxes and arrows. This chapter builds up Rust in small steps, and shows for each what the compiler says if you do it wrong. That's intentional: in Rust you spend much time in conversation with the compiler, and that's only unpleasant as long as you can't read it. The [next chapter](basics.md) covers the same more quickly.

## Boxes that don't change

```rust
fn main() {
    let apples = 5;                  // the type (i32) is worked out by the compiler
    let mut count = 0;               // mut: this one may change
    count += apples;
    count += 1;
    println!("{apples} apples, count {count}");
}
```

```output
5 apples, count 6
```

Without `mut`, a variable stays as it is. Leave it out, and you hear:

```text
error[E0384]: cannot assign twice to immutable variable `count`
2 |     let count = 0;
  |         ----- first assignment to `count`
3 |     count += 1;
  |     ^^^^^^^^^^ cannot assign twice to immutable variable
help: consider making this binding mutable
2 |     let mut count = 0;
  |         +++
```

Learn to read this now, since it's always built the same way:

1. **First line**: what's wrong, with a number. (`rustc --explain E0384` tells more.)
2. `^^^^`: **here** it went wrong. `----`: **this** is part of the reason.
3. **help**: often the finished solution. `+++` is what you should insert.

Why this way round? Most variables never change. If one does, the reader should know.

## Types, and no secret conversions

| Type | For |
|---|---|
| `i32`, `i64` | whole numbers, 32 or 64 bits |
| `u8`, `u32`, `u64` | without negatives |
| `usize` | positions and lengths |
| `f64` | decimals |
| `bool`, `char` | true/false; one Unicode character |

```rust
fn main() {
    let n: i32 = 5;
    let big: i64 = n.into();                    // always fits
    let half = n as f64 / 2.0;                  // "as" converts, and may cut off
    println!("{big} {half} {}", 7 / 2);
    println!("{:?} {:?}", 250u8.checked_add(10), 250u8.wrapping_add(10));
}
```

```output
5 2.5 3
None 4
```

`let big: i64 = n;` isn't allowed ("expected `i64`, found `i32`"). C would convert silently, and that's where many of its traps come from.

The last line shows what happens when a box is too small. A `u8` ends at 255. `checked_add` answers "doesn't fit" (`None`), and `wrapping_add` begins again at 0. A plain `+` stops the program in a debug build, rather than calculating on with a wrong number.

`{}` prints for people, and `{:?}` prints for debugging. `println!` has an exclamation mark because it's a **macro**: it's expanded while compiling, and so it can check the placeholders.

## Functions and blocks give a value

```rust
fn price(cents: i32, member: bool) -> i32 {
    let discount = if member { 10 } else { 0 };      // if has a value
    cents - cents * discount / 100                   // no semicolon: this is the result
}

fn main() {
    println!("{} {}", price(1000, true), price(1000, false));
    for i in 0..3 { print!("{i} "); }                // 0, 1, 2
    for i in 1..=3 { print!("{i} "); }               // 1, 2, 3
    println!();
}
```

```output
900 1000
0 1 2 1 2 3
```

**The last expression without a semicolon is the result.** Put a semicolon there by mistake, and you get "expected `i32`, found `()`". `()` means "nothing". If you see it in an error message, look for a semicolon too many.

## Struct: things that belong together

```rust
struct Book { title: String, pages: u32, read: u32 }

impl Book {                                             // the functions belonging to it
    fn new(title: &str, pages: u32) -> Book {           // no self: called as Book::new(...)
        Book { title: title.to_string(), pages, read: 0 }
    }
    fn left(&self) -> u32 { self.pages - self.read }    // &self: only looks
    fn read_on(&mut self, n: u32) {                     // &mut self: changes
        self.read = (self.read + n).min(self.pages);
    }
}

fn main() {
    let mut b = Book::new("Dune", 600);
    b.read_on(150);
    println!("{}: {} pages left", b.title, b.left());
}
```

```output
Dune: 450 pages left
```

From the first line of a method you can see what it does to your object: `&self` looks, `&mut self` changes, and `self` uses it up. In C it was a comment, if that.

## Enum: one of several

A traffic light is red *or* yellow *or* green. A payment is by cash, *or* by card with a number. An **enum** lists the possibilities, and each may carry data of its own:

```rust
enum Payment {
    Cash,
    Card { last4: u16 },
    Voucher(String, u32),                    // code, cents
}

fn describe(p: &Payment) -> String {
    match p {                                // which one is it? and take out its data
        Payment::Cash => "cash".to_string(),
        Payment::Card { last4 } => format!("card ending in {last4}"),
        Payment::Voucher(code, cents) if *cents == 0 => format!("voucher {code}, used up"),
        Payment::Voucher(code, _) => format!("voucher {code}"),
    }
}

fn main() {
    for p in [Payment::Cash, Payment::Card { last4: 4242 }, Payment::Voucher("XMAS".into(), 0)] {
        println!("{}", describe(&p));
    }
}
```

```output
cash
card ending in 4242
voucher XMAS, used up
```

Now see what happens if you forget one:

```text
error[E0004]: non-exhaustive patterns: `Light::Yellow` not covered
5 |     match light {
  |           ^^^^^ pattern `Light::Yellow` not covered
```

That looks strict, and is one of the best things about Rust. If you add a fourth kind of payment in a year, the compiler shows you *every* place that has to deal with it.

## Option: perhaps nothing

In C, "nothing" is `NULL`, and if you forget to check, it crashes. In Rust, "perhaps nothing" is a type of its own, an ordinary enum: `enum Option<T> { None, Some(T) }`. You can't get at the content without saying what happens with `None`.

```rust
fn first_long(words: &[&str], n: usize) -> Option<usize> {      // the position, if there is one
    for (i, w) in words.iter().enumerate() {
        if w.len() >= n { return Some(i); }
    }
    None
}

fn main() {
    let words = ["tea", "sugar", "milk"];
    match first_long(&words, 5) {                                // 1. deal with both
        Some(i) => println!("found at {i}: {}", words[i]),
        None => println!("none"),
    }
    if let Some(i) = first_long(&words, 4) { println!("{}", words[i]); }    // 2. only if there is one
    println!("{}", first_long(&words, 9).unwrap_or(0));          // 3. with a substitute
    let Some(i) = first_long(&words, 3) else { return };         // 4. otherwise leave
    println!("{i}");
}
```

```output
found at 1: sugar
sugar
0
0
```

There's also `.unwrap()`: "I'm sure, crash if not". Fine for trying things out. In finished code, each one is a claim you should be able to give reasons for (`.expect("list is never empty here")`).

## Result: worked, or a reason why not

The same idea for errors: `enum Result<T, E> { Ok(T), Err(E) }`.

```rust
fn parse_line(line: &str) -> Result<(String, i32), String> {     // "tea 250"
    let (name, cents) = line.split_once(' ').ok_or(format!("no space in {line:?}"))?;
    let cents = cents.parse::<i32>().map_err(|e| format!("{cents:?}: {e}"))?;
    Ok((name.to_string(), cents))
}

fn total(text: &str) -> Result<i32, String> {
    let mut sum = 0;
    for line in text.lines() {
        let (_, cents) = parse_line(line)?;                       // error? then leave with it
        sum += cents;
    }
    Ok(sum)
}

fn main() {
    println!("{:?}", total("tea 250\nmilk 120"));
    println!("{:?}", total("tea 250\nmilk"));
    println!("{:?}", total("tea 2x0"));
}
```

```output
Ok(370)
Err("no space in \"milk\"")
Err("\"2x0\": invalid digit found in string")
```

The question mark **`?`** is short for: "if it's `Ok`, give me the content. If it's `Err`, return it from this function at once." So errors travel upwards, visibly, at every place where they can occur. It only works in functions that themselves return a `Result` (or `Option`).

## Vec, String and loops over them

```rust
use std::collections::HashMap;

fn main() {
    let mut v: Vec<i32> = Vec::new();                  // the growing list you built by hand in C
    v.push(3); v.push(1); v.push(2);
    v.sort();
    println!("{v:?}, {} items, last {:?}", v.len(), v.last());

    for x in &v { print!("{} ", x * 10); }             // & : only look at it
    println!();
    for x in &mut v { *x += 1; }                       // &mut : change each one
    println!("{v:?}");

    let big: Vec<i32> = v.iter().filter(|x| **x > 2).map(|x| x * x).collect();
    println!("{big:?}");

    let mut count: HashMap<char, u32> = HashMap::new();
    for c in "banana".chars() { *count.entry(c).or_insert(0) += 1; }
    println!("a: {}", count[&'a']);
}
```

```output
[1, 2, 3], 3 items, last Some(3)
10 20 30 
[2, 3, 4]
[9, 16]
a: 3
```

Read the chain aloud: *go through v, keep those larger than 2, square each, collect into a list*. `|x| x * x` is a small function without a name (**closure**). If a chain gives you trouble, write a loop. That's no shame, and equally fast.

## The most frequent beginners' questions

- **`String` or `&str`?** `String` *owns* the text and can change it. `&str` only *looks* at text somewhere. In structs usually `String`, in function parameters usually `&str`.
- **Why `*x`?** `x` is a reference (an arrow), and `*x` is what it points to. This is the same as in C. Often Rust does it for you.
- **"value used after move"?** That's [ownership](ownership-by-hand.md), the next big step, with a chapter of its own.
- **How do I get started?** `cargo new test`, write, `cargo run`. `cargo check` only checks, and is faster. `cargo clippy` gives tips.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Immutable, `mut` | Can't be changed; may be changed |
| Expression, `()` | Something with a value; the empty value |
| Method, associated function | With `self`; without (`Book::new`) |
| Enum, variant | One of several; one of the possibilities |
| Pattern matching, exhaustive | Telling apart and taking out; all cases covered |
| `Option`, `Result` | Perhaps nothing; perhaps an error |
| `unwrap`, panic | Content or crash; the crash |
| Closure | Function without a name, which may use its surroundings |
| Macro | Expanded while compiling, with `!` |

## Exercises

1. Write `fn grade(points: u32) -> char` with `match` and ranges (`90..=100 => 'A'`). What does the compiler say if you leave out `_`?
2. Add a kind of payment `Transfer { iban: String }`, without changing `describe`. Read the message.
3. Write `fn divide(a: f64, b: f64) -> Option<f64>`. When is it `None`?
4. Take the C exercise "count how often a character occurs", and write it in Rust, once with a loop and once as a chain.
5. Put a semicolon after the last line of `price`, and explain the message.

<details><summary>Answers</summary>

1. `u32` values such as 101 aren't covered: "non-exhaustive patterns".
3. For `b == 0.0`: `if b == 0.0 { None } else { Some(a / b) }`.
4. `text.chars().filter(|&x| x == c).count()`.
5. The function then returns `()` rather than `i32`. The compiler even says "remove this semicolon to return this value".

</details>

## Going deeper

- *The Rust Programming Language* ("the book"), chapters 1 to 9. Free at doc.rust-lang.org.
- **Rustlings**: small broken programs that you repair. The best practice there is for this stage.
- "A half-hour to learn Rust", Amos Wenger (fasterthanli.me): for reading others' code.
