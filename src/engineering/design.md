# Software design

Writing a program that works is the easy half. The difficult one: it should still be possible to *change* it in three years. All of software design is about this single question.

## The enemy is complexity

John Ousterhout names three signs:

- **Change amplification**: one small change, 15 places.
- **Cognitive load**: how much do you have to keep in your head to do anything here?
- **Unknown unknowns**: you don't even know what you should have known. This is the worst kind.

And two causes: **dependencies** and **obscurity**.

## Deep modules

The best idea for dividing: a module has an **interface** (what others need to know) and an **implementation** (what they don't). Good modules are *deep*: small interface, much behind it.

`open`, `read`, `write`, `close`: four functions, and behind them file systems, caches, drivers, permissions, networks. This interface is 50 years old. The opposite: a class with 12 methods that only pass on. It adds an interface and hides nothing.

**Information hiding** (Parnas, 1972): each module hides *one decision that could change*: the file format, the database, the algorithm. Don't divide by the order of the steps ("read", "process", "write"), or else all of them know the format.

## Coupling and cohesion

- **Cohesion**: what changes together stands together.
- **Coupling**: how much do modules know about each other?

A tool from practice: look in the Git history to see which files are always changed together. If they are far apart, the division is wrong.

## Make wrong states impossible

From the types part, and worth its weight in gold: **parse, don't validate**. At the edge, turn unsafe input into a type that can only be right. Inside, nobody has to check again.

```rust
mod order {
    #[derive(Debug, Clone, PartialEq)]
    pub struct Email(String);                                         // private field: only `parse` creates it
    impl Email {
        pub fn parse(s: &str) -> Result<Self, String> {
            let ok = s.split_once('@').is_some_and(|(a, b)| !a.is_empty() && b.contains('.'));
            if ok { Ok(Email(s.trim().to_lowercase())) } else { Err(format!("not an email address: {s:?}")) }
        }
    }

    // Not `paid: bool, shipped: bool, tracking: Option<String>`, which permits 8 combinations, most of them nonsense.
    #[derive(Debug, Clone, PartialEq)]
    pub enum State { Open, Paid { cents: u64 }, Shipped { tracking: String } }

    #[derive(Debug)]
    pub struct Order { pub customer: Email, state: State }
    impl Order {
        pub fn new(customer: Email) -> Self { Order { customer, state: State::Open } }
        pub fn pay(&mut self, cents: u64) -> Result<(), String> {
            match self.state { State::Open => { self.state = State::Paid { cents }; Ok(()) }
                               ref s => Err(format!("cannot pay when {s:?}")) }
        }
        pub fn ship(&mut self, tracking: &str) -> Result<(), String> {
            match self.state { State::Paid { .. } => { self.state = State::Shipped { tracking: tracking.into() }; Ok(()) }
                               ref s => Err(format!("cannot ship when {s:?}")) }
        }
    }
}

fn main() {
    use order::*;
    println!("{:?}", Email::parse("nobody"));
    let mut o = Order::new(Email::parse("Ada@Example.org").unwrap());
    println!("{:?}", o.ship("X1"));
    println!("{:?} {:?} {:?}", o.pay(1999), o.ship("X1"), o.pay(1999));
    println!("{o:?}");
}
```

```output
Err("not an email address: \"nobody\"")
Err("cannot ship when Open")
Ok(()) Ok(()) Err("cannot pay when Shipped { tracking: \"X1\" }")
Order { customer: Email("ada@example.org"), state: Shipped { tracking: "X1" } }
```

## Functional core, imperative shell

Decisions into **pure** functions (data in, data out). Input and output in a thin layer around them. The core can then be tested without a database, a clock or a network. If you take only one thing from this chapter, take this or deep modules.

## The famous rules, and their limits

- **DRY** (don't repeat yourself): each piece of *knowledge* in one place. But two pieces of code that happen to look alike aren't the same knowledge. If you join them, you soon have a function with six switches. "Duplication is far cheaper than the wrong abstraction" (Sandi Metz). A rule of thumb: join them from the third time on.
- **YAGNI**: you aren't gonna need it. Don't build for imagined futures. But do keep open what would be *expensive* to change: data formats, public interfaces.
- **KISS**: the simplest that works. *Simple* (not intertwined) isn't the same as *easy* (familiar). (This distinction comes from Rich Hickey.)
- **SOLID**: five rules for object-oriented design. The most useful: *dependency inversion*: the core knows no database, only an interface it has defined itself.
- **Law of Demeter**: don't reach through three objects: `a.b().c().d()`.

These rules are advice and contradict one another. The question behind all of them is always: *what change is probable, and does this make it cheaper?*

## Design patterns

The book of the "Gang of Four" (1994) collected 23. Many have disappeared into languages: *Strategy* = pass a function. *Iterator* = `for`. *Visitor* = `match`. *Singleton* = global variable in a suit, avoid it. Still useful as words: **adapter** (make it fit), **façade** (simple front), **observer** (events), **decorator** (wrap), **builder**, **command**.

## Architecture

- **Layers**: interface → logic → data. Works.
- **Hexagonal / ports and adapters**: the logic in the middle, everything technical as an exchangeable adapter around it.
- **Event-driven**, **CQRS**, **microservices**: see back end. Begin with a **modular monolith**.
- **Domain-driven design**: speak the language of the subject in the code (*ubiquitous language*). "Customer" means something different in sales than in support: two models with a boundary (*bounded context*), and not one that fits neither.

**Architecture** is what's hard to change later. For such decisions, take time and write them down (**ADR**: context, decision, consequences, half a page). Decide everything else quickly.

## Drawing it: UML and simpler

In the 1990s, **UML** was meant to describe whole programs in diagrams before anyone wrote them. That failed: the drawings were out of date on the second day. But some of it is worth keeping, as a *sketch*:

- **Sequence diagram**: who calls whom, in what order. The best picture for protocols and services.
- **State diagram**: which states, which transitions. For orders, connections, payments.
- **Class diagram**: fields and relationships. An arrow with a hollow head = "is a", a filled diamond = "consists of".
- **C4 model**: four zoom levels: system in its surroundings → applications → components → code. Usually the first two are enough.

```text
Browser          Shop            Payment
   │── order ─────→│                │
   │               │── charge ─────→│
   │               │←── ok ─────────│
   │←── thanks ────│                │
```

Draw as text (Mermaid, PlantUML), next to the code, so that changes show up in the diff.

## Names and comments

A name is the smallest interface. If you can't find a good one, the thing probably isn't one thing. **Comments** say *why* and what can't be seen: units, bounds, reasons, traps. If a comment repeats the code, delete it.

## Changing

**Refactoring**: changing the structure *without* changing the behaviour, in small steps with tests. Never in the same commit as a new function. "First make the change easy, then make the easy change" (Kent Beck).

**Technical debt**: a deliberate loan can be good. The interest: every change takes longer. Debts you don't know about are the bad ones.

**Rewriting everything?** Almost always takes three times as long, and loses the thousand small fixes that nobody remembers. Better: replace it piece by piece (**strangler fig**).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Abstraction, leaky | Leaving out details; details get through after all |
| Coupling, cohesion | Dependence between; belonging together within |
| Invariant | Is always true |
| Dependency injection | Getting passed what you need |
| Boilerplate, glue code | Repeated scaffolding; connecting code |
| God object | Can and knows everything |
| Code smell | Sign that something is wrong |
| Bikeshedding | Long arguments over trifles |
| Chesterton's fence | Don't remove what you don't understand |
| Footgun | Invites you to make a mistake |
| UML, C4 | Diagram language; four zoom levels |

## Exercises

1. Take a file of your own. For each function: what decision does it hide?
2. Find a struct with several `bool`s or `Option`s. Which combinations make no sense? Turn it into an enum.
3. Take a function with input/output and calculation mixed, and separate core and shell.

## Going deeper

- *A Philosophy of Software Design*, John Ousterhout. 180 pages, the best book on the subject.
- "Simple Made Easy", Rich Hickey (talk).
- "On the Criteria To Be Used in Decomposing Systems into Modules", David Parnas, 1972.
- *Refactoring*, Martin Fowler. *Tidy First?*, Kent Beck.
