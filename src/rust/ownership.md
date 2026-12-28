# Ownership, borrowing and lifetimes

If the borrow checker and you are not friends yet, begin with [step by step](ownership-by-hand.md).

This is the idea that sets Rust apart. In the C part we said: for each allocation, be clear about who must free it. In Rust, the compiler knows, and checks.

## Three rules of ownership

1. Each value has exactly one **owner**: a variable, a field, an element of a collection.
2. When the owner goes out of scope, the value is **dropped**: its memory is freed, its file is closed.
3. Assigning or passing a value **moves** it. The old name can no longer be used.

```rust,ignore
let a = String::from("hello");
let b = a;              // moved: b is the owner now
println!("{a}");        // error[E0382]: borrow of moved value: `a`
```

In memory, a move copies three words (pointer, length, capacity). The text stays where it is. Were both names usable, both would free it: a double free.

Small plain types such as integers, `bool` and `&T` are `Copy`: they are simply copied, and nothing is lost. For a real copy of the rest, write `a.clone()`, so that the cost is visible.

Rule 2 is called **RAII** (resource acquisition is initialisation), and comes from C++. It works for all resources: a `MutexGuard` unlocks when it is dropped, so you cannot forget to unlock.

## Borrowing

Moving in and out of each function would be tedious. So you can lend a value, by a **reference**:

- `&T`, a **shared** reference: for reading. There may be any number at the same time.
- `&mut T`, an **exclusive** reference: for reading and writing. There may be only one, and no shared ones beside it.

**Many readers or one writer.** You know this from cache coherence and read–write locks. Here it is checked at compile time, at no cost while running.

```rust
fn longest_line(text: &str) -> usize {
    text.lines().map(|l| l.len()).max().unwrap_or(0)
}

fn shout(text: &mut String) {
    text.push('!');
}

fn main() {
    let mut s = String::from("one\nthree\nsix");
    println!("{}", longest_line(&s));      // lend for reading
    shout(&mut s);                         // lend for writing
    println!("{}", s.ends_with('!'));      // s is still ours
}
```

```output
5
true
```

## What the rule prevents

**Iterator invalidation** is a classic crash in C++:

```rust,ignore
let mut v = vec![1, 2, 3];
let first = &v[0];
v.push(4);              // error: cannot borrow `v` as mutable
println!("{first}");    //        because it is also borrowed as immutable
```

`push` may move the array to a larger place. Then `first` would point to freed memory. The error is not pedantry. It is a real bug, found before it happened.

**Data races** need two threads with access to the same data, at least one of them writing. The rule excludes just that.

It also helps the optimiser, which knows that `&mut` does not overlap anything (`restrict` everywhere).

## Lifetimes

A reference must not outlive what it points to. Usually the compiler can see that alone. When a function returns a reference, it must know which argument it comes from:

```rust
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

struct Parser<'a> {
    rest: &'a str,          // borrows from the input, copies nothing
}

impl<'a> Parser<'a> {
    fn word(&mut self) -> Option<&'a str> {
        self.rest = self.rest.trim_start();
        if self.rest.is_empty() { return None; }
        let end = self.rest.find(' ').unwrap_or(self.rest.len());
        let (word, rest) = self.rest.split_at(end);
        self.rest = rest;
        Some(word)
    }
}

fn main() {
    println!("{}", longer("tea", "coffee"));
    let mut p = Parser { rest: "  views into   the input" };
    while let Some(w) = p.word() { print!("[{w}]"); }
    println!();
}
```

```output
coffee
[views][into][the][input]
```

Read `'a` as "some region of the program". The signature of `longer` says: the result is valid as long as *both* inputs are. Lifetimes change nothing about how long things live. They only *describe* it, so that the compiler can check callers and callee separately.

`'static` means "may live for the entire run", like literals in the program.

Rules of thumb: if you are writing many lifetimes, consider owning the data instead. Structs that own their data are simpler. Use borrowing structs for short-lived helpers such as parsers and iterators.

## When one owner is not enough

| Need | Type | Cost |
|---|---|---|
| Shared ownership, one thread | `Rc<T>` | a counter |
| Shared ownership, several threads | `Arc<T>` | an atomic counter |
| Changing through a shared reference | `Cell`, `RefCell` | check while running |
| The same between threads | `Mutex`, `RwLock`, atomics | locking |
| Owned or borrowed, as it happens | `Cow` | a tag |

**Interior mutability** (`RefCell`, `Mutex`) moves the check of the borrowing rule from compile time to run time. `Rc<RefCell<T>>` everywhere is a sign that you are writing Java in Rust.

## Graphs and trees

A tree is easy: `children: Vec<Node>`, and parents own their children. A doubly linked list or a graph has no single owner. The best answer usually is what you already know from the chapter on allocators: **put all nodes in one `Vec` and use indices**.

```rust
struct Graph { nodes: Vec<Node> }
struct Node { name: &'static str, edges: Vec<usize> }

impl Graph {
    fn add(&mut self, name: &'static str) -> usize {
        self.nodes.push(Node { name, edges: vec![] });
        self.nodes.len() - 1
    }
}

fn main() {
    let mut g = Graph { nodes: vec![] };
    let (a, b) = (g.add("a"), g.add("b"));
    g.nodes[a].edges.push(b);
    g.nodes[b].edges.push(a);                      // a cycle, without any trouble
    let next = g.nodes[a].edges[0];
    println!("a -> {} -> {}", g.nodes[next].name, g.nodes[g.nodes[next].edges[0]].name);
}
```

```output
a -> b -> a
```

## When the borrow checker says no

1. **Shorten the borrow.** Take what you need out first (`let n = v.len();`), and then change.
2. **Split the borrow.** Two fields of a struct can be borrowed separately. For slices there is `split_at_mut`.
3. **Collect the changes**, and apply them after the loop.
4. **`std::mem::take`** takes a value out and leaves an empty one.
5. **Clone.** For small things in code that is not hot, that is quite all right.
6. Otherwise ask whether the design has unclear ownership. Often that is the actual message.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Move | Handing over ownership |
| Borrow | Using without owning |
| Lifetime | The region in which a reference is valid |
| Drop | Cleaning up at the end of the scope |
| RAII | Resources tied to scopes |
| Borrow checker | The part of the compiler that checks the rules |
| Interior mutability | Changing behind a shared reference, with checks |
| Aliasing XOR mutability | Many readers or one writer |
| Zero-copy parsing | Results that point into the input |

## Exercises

1. Why does this not compile? `fn f() -> &String { let s = String::new(); &s }`
2. In which cases does `for x in v` differ from `for x in &v`?
3. Which bug from the C part does each of the rules prevent: single owner, no use after move, many readers or one writer, lifetimes?
4. Write a singly linked stack with `Option<Box<Node>>`.

<details><summary>Answers</summary>

1. `s` is dropped at the end, and the reference would dangle. Return the `String` itself.
2. The first consumes v and yields owned items. The second only borrows it.
3. Leaks mostly, and double free; use after free by the old name; iterator invalidation and data races; dangling pointers.
4. `push`: `self.head = Some(Box::new(Node { value, next: self.head.take() }))`. `pop`: `self.head.take().map(|n| { self.head = n.next; n.value })`.

</details>

## Going deeper

- "Learning Rust With Entirely Too Many Linked Lists" (free online). Ownership, taught by the hardest example.
- *Rust for Rustaceans*, Jon Gjengset, once you have a few months of practice.
