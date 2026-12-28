# Traits, generics and errors

Rust has no inheritance. What types have in common is described by **traits**.

## Traits

A trait is a list of methods that a type promises to have, as an interface is in other languages:

```rust
trait Describe {
    fn name(&self) -> String;
    fn describe(&self) -> String {              // a default, may be replaced
        format!("this is {}", self.name())
    }
}

struct Dog;
impl Describe for Dog {
    fn name(&self) -> String { "a dog".into() }
}
impl Describe for i32 {                         // also for types that exist already
    fn name(&self) -> String { format!("the number {self}") }
}

fn all(items: &[&dyn Describe]) {               // chosen while running (vtable)
    for i in items { println!("{}", i.describe()); }
}
fn one<T: Describe>(item: T) -> usize {         // chosen when compiling (a copy per type)
    item.describe().len()
}

fn main() {
    all(&[&Dog, &7]);
    println!("{} {}", one(Dog), one(7));
}
```

```output
this is a dog
this is the number 7
13 20
```

`T: Describe` is a **trait bound**. Unlike C++ templates, a generic function is checked *once*, against its bounds, so errors appear at its definition.

`dyn Trait` stores a pointer to the data and one to the vtable. Use it for mixed collections and plug-ins, or to keep the program small. Use generics by default.

**The orphan rule**: you may implement a trait for a type only if at least one of the two is yours. Otherwise two libraries could contradict each other. The way out is a newtype.

## Traits you should know

| Trait | Gives |
|---|---|
| `Debug`, `Display` | `{:?}`, `{}` |
| `Clone`, `Copy` | explicit, implicit copying |
| `PartialEq`, `Eq`, `Hash` | `==`, keys in a `HashMap` |
| `PartialOrd`, `Ord` | `<`, sorting |
| `Default` | a standard value |
| `From`, `Into` | conversion |
| `Iterator`, `IntoIterator` | `for`, and 70 methods for free |
| `Deref` | `Box<T>` and `String` behave like what they contain |
| `Drop` | cleaning up |
| `Fn`, `FnMut`, `FnOnce` | closures: read, change, or consume what they captured |
| `Send`, `Sync` | may move to another thread; may be shared |

Operators are traits too: `a + b` calls `Add::add`.

Implementing `Iterator` needs a single method:

```rust
struct Collatz(u64);

impl Iterator for Collatz {
    type Item = u64;                       // an associated type
    fn next(&mut self) -> Option<u64> {
        if self.0 == 0 { return None; }
        let now = self.0;
        self.0 = match now { 1 => 0, n if n % 2 == 0 => n / 2, n => 3 * n + 1 };
        Some(now)
    }
}

fn main() {
    println!("{:?}", Collatz(6).collect::<Vec<_>>());
    let (start, len) = (1..10_000u64).map(|n| (n, Collatz(n).count()))
        .max_by_key(|&(_, len)| len).unwrap();
    println!("the longest below 10000 starts at {start}: {len} steps");
}
```

```output
[6, 3, 10, 5, 16, 8, 4, 2, 1]
the longest below 10000 starts at 6171: 262 steps
```

## Errors

Two kinds, treated differently:

- **Bugs** (index out of range, a broken invariant): `panic!`. The program cannot sensibly go on.
- **Expected failures** (file missing, bad input, network down): return `Result<T, E>`.

`?` means "if it is an error, return it from this function; otherwise give me the value". It also converts the error type through `From`:

```rust
use std::fmt;

#[derive(Debug)]
enum ConfigError {
    Missing(&'static str),
    BadNumber { key: &'static str, source: std::num::ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Self::Missing(key) => write!(f, "{key} is missing"),
            Self::BadNumber { key, source } => write!(f, "{key}: {source}"),
        }
    }
}
impl std::error::Error for ConfigError {}

fn get(text: &str, key: &'static str) -> Result<u32, ConfigError> {
    let value = text.lines()
        .find_map(|l| l.strip_prefix(key)?.strip_prefix('='))
        .ok_or(ConfigError::Missing(key))?;
    value.trim().parse().map_err(|source| ConfigError::BadNumber { key, source })
}

fn area(text: &str) -> Result<u32, ConfigError> {
    Ok(get(text, "width")? * get(text, "height")?)
}

fn main() {
    for text in ["width=3\nheight=4", "width=3", "width=3\nheight=tall"] {
        match area(text) {
            Ok(a) => println!("area {a}"),
            Err(e) => println!("error: {e}"),
        }
    }
}
```

```output
area 12
error: height is missing
error: height: invalid digit found in string
```

Every line that can fail shows it, and the normal case stays readable.

In practice: libraries define error enums (the `thiserror` crate writes the boilerplate). Applications use `anyhow`, one type for all errors, and add context: `.with_context(|| format!("reading {path}"))?`.

`unwrap()` says "panic if this is an error". It is fine in tests, examples, and where failure is truly impossible. Then `expect("why it cannot fail")` is better.

## Designing with types

**Newtype**: `struct UserId(u64);` costs nothing and prevents confusion.

**Type state**: let the type say which state something is in. Then wrong sequences do not compile:

```rust,ignore
let conn = Connection::<Closed>::new(addr);
conn.send(b"hi");                // error: no method `send` for Connection<Closed>
let conn = conn.open()?;         // consumes the closed one, returns Connection<Open>
conn.send(b"hi")?;
```

Because `open` *consumes* the old value, nobody can go on using it. This works only with ownership.

**Builder**: `Request::new(url).header("a", "b").timeout(5).send()`, for want of named arguments.

## Macros

`println!` and `vec!` are **macros**, which you can tell by the `!`. They are expanded into code before type checking. `macro_rules!` defines them by patterns. **Procedural** macros are functions from tokens to tokens: `#[derive(Serialize)]` from the `serde` crate writes a serialiser for your type.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Trait bound | The requirement on a generic type |
| Trait object, `dyn` | A value of unknown type with a vtable |
| Associated type | A type that belongs to an implementation |
| Blanket implementation | `impl<T: Display> ToString for T`: for all at once |
| Orphan rule | Trait or type must be your own |
| Object-safe, dyn-compatible | Can be used with `dyn` |
| ZST | Zero-sized type: exists only for the compiler |
| Type-state pattern | States as types |

## Exercises

1. When does `Vec<Box<dyn Shape>>` make sense, and when is an enum better?
2. Write a generic `fn largest<T: PartialOrd>(v: &[T]) -> Option<&T>`. Why not require `Ord`?
3. Why can `f64` not be a key in a `HashMap`?
4. Implement `Add` and `Mul<f64>` for a `struct Vec2 { x: f64, y: f64 }`.

<details><summary>Answers</summary>

1. If others should be able to add kinds of shapes. If you know all of them, an enum is faster and clearer. This is the expression problem.
2. With `PartialOrd` it works for `f64`, though a NaN gives odd results. `Ord` would exclude floats.
3. NaN ≠ NaN, so it is not `Eq`.
4. `impl std::ops::Add for Vec2 { type Output = Vec2; fn add(self, o: Vec2) -> Vec2 { … } }`, and likewise with `Mul<f64>`.

</details>

## Going deeper

- *Rust Design Patterns* (free online book).
- "Error Handling in Rust", Andrew Gallant (blog).
- *Zero To Production In Rust*, Luca Palmieri, to see it all in a real service.
