# Ownership and borrowing, step by step

This is the part of Rust at which people lose heart. The rules are short. What's missing is usually the *picture* behind them, and a plan for when the compiler refuses. Both are here. If you know [pointers in C](../c/pointers-by-hand.md), you already know the problems that Rust solves.

## The question behind it

In C there were these five ways to crash. Nearly all come from one unanswered question: **who has to give this memory back, and when?** Forget it: leak. Two do it: double free. Too early: use after free.

Rust's answer: **each value has exactly one owner. When the owner goes, the value goes.** The compiler checks it, and there's no garbage collector.

```rust
struct Loud(&'static str);
impl Drop for Loud { fn drop(&mut self) { println!("  {} is freed", self.0); } }     // called at the end of its life

fn main() {
    let _a = Loud("a");
    {
        let _b = Loud("b");
        println!("inside");
    }                                    // b's owner ends here
    println!("outside");
}                                        // and a's here
```

```output
inside
  b is freed
outside
  a is freed
```

Nobody wrote `free`. It's fixed when compiling where it happens: at the closing bracket.

## Moving

A `String` consists of two parts: a small one on the stack (address, length, space) and the text on the heap.

```text
let a = String::from("Ada");

a [ address | 3 | 3 ] ──→ "Ada"
```

What should happen with `let b = a;`? If only the small part were copied, there'd be *two* arrows to one text, and both would free it at the end. So Rust says: the text now belongs to `b`, and `a` is empty. It has **moved**.

```text
let b = a;

a   (no longer usable)
b [ address | 3 | 3 ] ──→ "Ada"
```

Calling a function is the same: you *give away* what you pass.

```rust,ignore
fn print_it(text: String) { println!("{text}"); }      // text is the new owner, and frees it at the end

fn main() {
    let name = String::from("Ada");
    print_it(name);
    println!("{name}");
}
```

```text
error[E0382]: borrow of moved value: `name`
6 |     let name = String::from("Ada");
  |         ---- move occurs because `name` has type `String`, which does not implement the `Copy` trait
7 |     print_it(name);
  |              ---- value moved here
8 |     println!("{name}");
  |                ^^^^ value borrowed here after move
note: consider changing this parameter type in function `print_it` to borrow instead if owning the value isn't necessary
```

Read it as a story from top to bottom: *here it was created, here you gave it away, here you want it again.* In C, this program would compile and read freed memory. And the last line already gives the best advice: don't *give* it, *lend* it.

**What isn't moved**: numbers, `bool`, `char` and other small things without a heap. They're simply copied (`Copy`), because nothing has to be freed.

## Borrowing: lending instead of giving

A reference `&` is an arrow to something that belongs to someone else.

```rust
fn print_it(text: &str) { println!("{text}"); }            // looks
fn shout(text: &mut String) { text.push('!'); }            // changes
fn swallow(text: String) -> usize { text.len() }           // takes for good

fn main() {
    let mut name = String::from("Ada");
    print_it(&name);                                       // lent
    shout(&mut name);                                      // lent for changing
    print_it(&name);
    let n = swallow(name);                                 // given away: from now on name is gone
    println!("{n}");
}
```

```output
Ada
Ada!
4
```

Compare it with a book:

| | | How many at the same time |
|---|---|---|
| `&book` | you may read it | any number |
| `&mut book` | you may write in it | one, and nobody reads meanwhile |
| `book` | it's yours now | one |

**Many readers or one writer, never both.** That's the whole rule. And how long does this last? *From the borrowing to the last use* of the arrow. This is what the compiler works out.

## Why one writer only

```rust,ignore
let mut list = vec![1, 2, 3];
let first = &list[0];          // an arrow into the list
list.push(4);
println!("{first}");
```

Think back to the growing list in C: when it's full, `push` gets new space, copies everything over, and frees the old. Where does `first` point then? *Into memory that's been freed.*

```text
before:  first ──→ [1][2][3]
after:   first ──→  (freed)           list ──→ [1][2][3][4]
```

```text
error[E0502]: cannot borrow `list` as mutable because it is also borrowed as immutable
3 |     let first = &list[0];
  |                  ---- immutable borrow occurs here
4 |     list.push(4);
  |     ^^^^^^^^^^^^ mutable borrow occurs here
5 |     println!("{first}");
  |                ----- immutable borrow later used here
```

Always look for the third mark: **"later used here"**. As long as this use exists, the arrow lives. So there are three ways out:

```rust
fn main() {
    let mut list = vec![1, 2, 3];

    let first = list[0];                     // 1. copy the value instead of pointing to it
    list.push(4);
    println!("{first}");

    let first = &list[0];                    // 2. use it BEFORE you change
    println!("{first}");
    list.push(5);

    let first = 0;                           // 3. remember the position rather than the place
    list.push(6);
    println!("{} {list:?}", list[first]);
}
```

```output
1
1
1 [1, 2, 3, 4, 5, 6]
```

## An arrow mustn't outlive its goal

```rust,ignore
let r;
{
    let x = 5;
    r = &x;
}
println!("{r}");
```

```text
error[E0597]: `x` does not live long enough
5 |         r = &x;
  |             ^^ borrowed value does not live long enough
6 |     }
  |     - `x` dropped here while still borrowed
7 |     println!("{r}");
  |                - borrow later used here
```

It's the C mistake "return the address of a local variable". Remedy: create `x` further out, or hand over the *value* rather than a reference. This gives a rule of thumb: **functions return what they've created as an owned value** (`String`, `Vec`), not as a reference.

## Lifetimes: only labels

Sometimes the compiler asks *you*:

```rust,ignore
fn longer(a: &str, b: &str) -> &str {
    if a.len() > b.len() { a } else { b }
}
```

```text
error[E0106]: missing lifetime specifier
1 | fn longer(a: &str, b: &str) -> &str {
  |              ----     ----     ^ expected named lifetime parameter
  = help: this function's return type contains a borrowed value, but the signature does not say
          whether it is borrowed from `a` or `b`
```

A fair question: the result is an arrow. What does it point to? If the caller throws `a` away, is the result still good? You answer with a label:

```rust
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {      // the result comes from a or from b
    if a.len() > b.len() { a } else { b }
}
fn first_word<'a>(text: &'a str, _hint: &str) -> &'a str {   // only from text, never from _hint
    text.split(' ').next().unwrap_or("")
}

fn main() {
    let text = String::from("tea with milk");
    let word;
    {
        let hint = String::from("short-lived");
        word = first_word(&text, &hint);                // allowed: word doesn't depend on hint
    }
    println!("{word} {}", longer("tea", "coffee"));
}
```

```output
tea coffee
```

`'a` is a *name*, not an instruction. It doesn't make anything live longer. It says: "these belong together". With only one reference as input, the compiler assumes the obvious, and you needn't write anything.

If you find yourself writing `'a` everywhere, you probably want to *own* the data instead. `String` in a struct rather than `&str`, and calm returns.

## When the compiler refuses: the plan

1. **Read the message as a story.** Where was it created? Where was it lent or given away? Where is it used *later*?
2. **"moved"?** Does the function really have to own it? If not: `&` in the parameter and in the call.
3. **"also borrowed"?** Can the *last use* of the arrow come earlier? Can you copy the small value out?
4. **"does not live long enough"?** Create the owner further out, or return an owned value.
5. **In a loop over `v`, you want to change `v`?** First collect the positions or new items, then change it afterwards. Or `retain`, `iter_mut`.
6. **Two `&mut` into the same struct?** Borrow the *fields* one by one, not the whole of it. For a slice, use `split_at_mut` or `swap`.
7. **Are you still stuck? Use `.clone()`.** Yes, really. It costs a copy, usually microseconds, and it's correct. Mark it with a comment, and come back when you know more. A clone that works beats an evening of despair.
8. **Do several really have to own it?** `Rc` (one thread), `Arc` (several). But first ask whether positions in a `Vec` will do.

Here is point 5 as an example:

```rust
fn main() {
    let mut scores = vec![3, 8, 1, 9, 4];
    // for s in &scores { if *s < 4 { scores.remove(...) } }     refused: reading and changing at once
    scores.retain(|&s| s >= 4);                                 // the tool made for it
    println!("{scores:?}");

    let doubled: Vec<i32> = scores.iter().filter(|&&s| s > 5).map(|s| s * 2).collect();   // first collect
    scores.extend(doubled);                                     // then change
    println!("{scores:?}");
    scores.swap(0, 1);                                          // two places at once, without two &mut
    println!("{scores:?}");
}
```

```output
[8, 9, 4]
[8, 9, 4, 16, 18]
[9, 8, 4, 16, 18]
```

## Does that ever stop?

Yes. After some weeks you design things so that the question hardly comes up: data has a clear owner, functions borrow for a short time, results are owned. This is good design in *every* language. Rust only insists.

And when you see a clever solution by others with `Pin<Box<dyn Future<Output = T> + Send + 'a>>`: that's for libraries. You need it later, or never.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Owner, drop | Responsible for freeing; the freeing |
| Move | Change of owner; the old name is invalid |
| `Copy`, `Clone` | Copied by itself; copied on request |
| Borrow, reference | Lend; the arrow |
| Shared, exclusive | `&`, many readers; `&mut`, one writer |
| Borrow checker | The part of the compiler that checks this |
| Lifetime, `'a` | How long a borrow is valid; a name for it |
| Dangling reference | Arrow to something that's gone: impossible in safe Rust |

## Exercises

First say what the compiler will object to, then try it.

1. `let a = vec![1]; let b = a; let c = a;`
2. `let mut s = String::from("x"); let r = &mut s; s.push('y'); r.push('z');` What if you swap the last two?
3. `let v = vec![String::from("a")]; let first = v[0];` Name three repairs.
4. Write `fn longest(words: &[String]) -> Option<&String>`. Why does it need no `'a`?
5. Take a program of your own in another language that changes a list while going through it. How would you do it in Rust?

<details><summary>Answers</summary>

1. The third: `a` has already been moved to `b`. `a.clone()` or `&a`.
2. Refused: `s` is used while `r` is still alive. Swapped, it's fine: the last use of `r` then comes before `s.push`.
3. You can't take a `String` out of the list by simply assigning. `&v[0]` (lend), `v[0].clone()` (copy), or `v.into_iter().next()` / `v.remove(0)` (really take it out; `remove` needs `mut`).
4. `words.iter().max_by_key(|w| w.len())`. There's only one reference as input, so the result can only come from there.

</details>

## Going deeper

- *The Rust Programming Language*, chapters 4 and 10.3.
- "Learning Rust With Entirely Too Many Linked Lists" (rust-unofficial.github.io/too-many-lists): the hard school, funny and thorough. After this chapter, not before.
- *Rust for Rustaceans*, Jon Gjengset, once you feel at home.
