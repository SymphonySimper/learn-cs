# Monoliths, services and boundaries

Where should the boundaries be in a large system? This question decides whether twenty people can work on it at the same time without getting in each other's way. It has less to do with technology than most believe.

## Coupling and cohesion

The two concepts on which everything hangs:

- **Cohesion**: does what is together belong together? High is good.
- **Coupling**: how much does one part have to know about another? Low is good.

Here is a test: imagine a typical change. How many parts do you have to touch? If "new field on the order" needs changes in six services, the boundaries are in the wrong place.

## Monolith

A monolith is *one* program with *one* deployment, and usually *one* database. The word sounds like an insult, and is mostly the right choice.

- Function calls instead of network calls: a million times faster, and they don't fail.
- One transaction can cover everything.
- Refactoring across boundaries with the compiler's help.
- One place for logs, tests, debugging.

It becomes difficult when 100 people work on it: builds take long, each deployment contains the changes of twenty others, one memory leak brings down everything.

## Modular monolith

One program, but with *real* internal walls. Each module has a small public interface. Nobody reaches into the tables of others. The build checks it. You get 80% of the advantages of services at 10% of the cost, and if a module really has to come out one day, the cut has already been made.

## Microservices

Each part is a program of its own, with its own database, its own deployment, its own team.

What you gain: teams deliver **independently**; separate scaling; separate failure; different technologies.

What you pay: everything from the last part. Network errors, distributed transactions, versions, tracing, twenty times the infrastructure, and local development becomes an art.

**Conway's law** (1968): "Organisations design systems which mirror their own communication structure." So microservices are a solution for an *organisational* problem. For five people they are only cost.

The worst result is the **distributed monolith**: many services that must be deployed together and call each other synchronously. All of the disadvantages, none of the advantages. A sure sign: several services use the same tables.

## Finding boundaries

**Domain-driven design** (Eric Evans) supplies the vocabulary:

- **Ubiquitous language**: the same words in conversation and in the code.
- **Bounded context**: within it, a word has exactly one meaning. "Customer" is something different for sales (interests, contacts) than for accounting (invoice address, tax number). Two models are *better* than one gigantic one that suits nobody.
- **Aggregate**: the things that must be consistent together, such as an order with its lines. Change only *one* aggregate per transaction. Between aggregates, eventual consistency is enough.
- **Anti-corruption layer**: a translator at the border to a foreign system, so that its concepts do not seep in.

Cut by **capability** (order, pay, ship), not by technical layers (UI team, database team), and not by nouns ("customer service" that everyone calls).

## Inside a program

**Ports and adapters** (hexagonal architecture): the rules in the middle know nothing of the outside. They define an interface, and the outside fulfils it.

```rust
#[derive(Debug, PartialEq)]
enum Refused { SoldOut, Declined }

trait Payments { fn charge(&mut self, cents: u32) -> bool; }          // a port

/// Only the rule: no HTTP, no SQL, no provider.
fn buy(stock: &mut u32, price: u32, count: u32, payments: &mut dyn Payments) -> Result<u32, Refused> {
    if *stock < count { return Err(Refused::SoldOut); }
    let total = if count >= 10 { price * count * 9 / 10 } else { price * count };
    if !payments.charge(total) { return Err(Refused::Declined); }
    *stock -= count;
    Ok(total)
}

struct Fake { limit: u32, charged: Vec<u32> }                          // an adapter, for tests
impl Payments for Fake {
    fn charge(&mut self, cents: u32) -> bool {
        let ok = cents <= self.limit;
        if ok { self.charged.push(cents); }
        ok
    }
}

fn main() {
    let (mut stock, mut pay) = (12, Fake { limit: 5000, charged: vec![] });
    println!("{:?}", buy(&mut stock, 400, 10, &mut pay));
    println!("{:?}", buy(&mut stock, 400, 5, &mut pay));
    println!("{:?}", buy(&mut stock, 9000, 1, &mut pay));
    println!("stock {stock}, charged {:?}", pay.charged);
}
```

```output
Ok(3600)
Err(SoldOut)
Err(Declined)
stock 2, charged [3600]
```

You can test this rule in microseconds. **Functional core, imperative shell** is the same idea in other words: compute in the middle, effects at the edge.

Do not overdo it. A program that only stores and shows data needs no ports. An interface with a single implementation, "in case", is a cost without a return.

## From old to new

Never rewrite everything at once. It takes three times as long, and the old one goes on changing meanwhile. **Strangler fig**: a proxy in front, and move one function after another to the new system, until the old one is empty.

## Writing decisions down

An **ADR** (architecture decision record) is one page. It gives the context, the decision, the alternatives and the consequences. In two years somebody will ask "why on earth …?", and the answer is there.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Coupling, cohesion | Dependence between parts; belonging together within one |
| Monolith, modular monolith | One program; one with inner walls |
| Microservice | Small service with its own data and deployment |
| Distributed monolith | Services that cannot be separated |
| Conway's law | Structure of the system = structure of the organisation |
| DDD, bounded context, aggregate | Modelling by domain; area with one language; unit of consistency |
| Hexagonal, clean, onion | Rules inside, technology outside |
| Strangler fig | Replacing piece by piece |
| ADR | Record of a decision |
| YAGNI | "You aren't gonna need it" |

## Exercises

1. A team of 6 builds a shop, and plans 14 services. What do you say?
2. In what sense is "product" something different for catalogue, warehouse and accounting?
3. Two services share a table. What is the danger, and what are ways out?

<details><summary>Answers</summary>

1. A modular monolith. A team that cannot build good modules does not get better with a network in between.
2. Catalogue: texts, pictures. Warehouse: weight, shelf, number. Accounting: tax rate, account. Only the ID is shared.
3. Nobody can change the schema any more without asking. One becomes the owner, and the other gets an API or a stream of changes. Or they belong together after all.

</details>

## Going deeper

- *Building Microservices*, Sam Newman, and "MonolithFirst", Martin Fowler.
- *Domain-Driven Design Distilled*, Vaughn Vernon: the short version.
- *A Philosophy of Software Design*, John Ousterhout. Short, and one of the best books on the subject.
