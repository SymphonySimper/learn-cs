# Consistency models and CAP

If data is on several machines, what may a reader see? The answer is a **contract** between system and programmer. A strong contract is easy to program with, and slow. A weak one is fast, and dangerous. This chapter puts them in order.

Careful, the word has two meanings. The C in ACID means "constraints hold". Here it is about: *how recent and in which order* are the values read?

## Linearisability: like one single copy

This is the strongest contract in common use. Each operation seems to happen at one single moment, between its start and its end. **As soon as one reader has seen the new value, all later ones see it.**

```text
real time ------------------------------------------------>
writer:   |---- write x=1 ----|
reader A:        |-- read: 1 --|
reader B:                          |-- read: ? --|       must be 1
```

If B gets the old 0, it is not linearisable, even if the write is not yet finished! A has seen 1, and B started later.

You can check a history mechanically: is there an order that respects real time and in which each read returns the last value written?

```rust
#[derive(Clone, Copy, Debug)]
enum Op { Write(i32), Read(i32) }
#[derive(Clone, Copy, Debug)]
struct Event { start: u32, end: u32, op: Op }

/// Tries to put the events in an order that explains everything seen.
fn linearisable(left: &[Event], value: i32) -> bool {
    if left.is_empty() { return true; }
    let first_end = left.iter().map(|e| e.end).min().unwrap();
    left.iter().enumerate().any(|(i, e)| {
        if e.start > first_end { return false; }          // another one was finished before it began
        let mut rest = left.to_vec();
        rest.remove(i);
        match e.op {
            Op::Write(v) => linearisable(&rest, v),
            Op::Read(v) => v == value && linearisable(&rest, value),
        }
    })
}

fn main() {
    let write = Event { start: 0, end: 10, op: Op::Write(1) };
    let a = Event { start: 3, end: 6, op: Op::Read(1) };
    let b = |v| Event { start: 7, end: 9, op: Op::Read(v) };
    println!("A sees 1, then B sees 1: {}", linearisable(&[write, a, b(1)], 0));
    println!("A sees 1, then B sees 0: {}", linearisable(&[write, a, b(0)], 0));
    println!("B alone sees 0:          {}", linearisable(&[write, b(0)], 0));
}
```

```output
A sees 1, then B sees 1: true
A sees 1, then B sees 0: false
B alone sees 0:          true
```

Jepsen checks real databases like that, only with cleverer search. In general the problem is NP-complete.

You *need* it for: locks, choosing a leader, uniqueness ("is this name still free?"), account balance.

## Weaker contracts

Here they are, from strong to weak:

- **Linearisable**: the system behaves like one copy, in real time.
- **Sequential**: all see *the same* order, and each node's own is kept. But it can lag behind real time.
- **Causal**: if you see an effect, you have also seen its cause. Concurrent things may appear in different orders. Strongest model that stays available during a network partition.
- **Session guarantees**: read your writes, monotonic reads.
- **Eventual**: if nobody writes any more, all agree *sometime*. In between, anything is possible.

Beside this stands **serializability** from the databases part. The difference is this:

- *Serializable*: about **transactions** over many objects; *some* order, not necessarily that of real time.
- *Linearisable*: about **one** object; the order of real time.
- **Strict serializable** means both at once. Spanner and FoundationDB offer it. It is the most convenient to program with, and the most expensive to run.

## CAP

Eric Brewer's theorem: if the network separates (**P**), you have to decide between

- **C** (linearisability): the part without a majority refuses to answer.
- **A**: every node that is alive answers, possibly with something outdated.

"Choose two out of three" is misleading. Partitions are not a choice; they happen. The real question is: **what do you do *when* it happens?**

- A cash machine offline: pay out up to 200 € and settle later (A), or refuse (C)?
- For a shopping cart, it is better to accept (A).
- For assigning a username, it is better to refuse (C).

The choice is not made for the whole system but for each operation.

## PACELC

The better formulation adds the everyday case: "if **P**artition, then **A** or **C**; **E**lse, **L**atency or **C**onsistency."

Even without failure, linearisability costs time, because somebody must be asked. If the copies are in Frankfurt and Virginia, each strongly consistent write costs at least 90 ms. That is physics.

| System | Partition | Otherwise |
|---|---|---|
| Spanner, etcd | C | C |
| Cassandra (default) | A | L |
| DynamoDB | A | your choice at each read |
| PostgreSQL with asynchronous follower | depends on failover | L |

## Living with weak consistency

- **Show it.** "Sending …" next to the message is honest.
- **Optimistic UI**: show the change at once, and correct it if the server refuses.
- **Compensate**: airlines overbook on purpose, and pay. Many business processes are eventually consistent and have been for centuries. A cheque is an asynchronous message.
- **Keep the invariants local**: divide 100 tickets into 50 for Europe and 50 for America. Each side sells without asking until its part is empty (**escrow**).

**CALM theorem**: what only ever *grows* (monotonic: collecting facts, sets, maxima) needs no coordination. Only when something can be taken back or something must be *finally complete* do nodes have to agree. A good question in design: can I formulate it so that it only grows?

## Jargon you can now read

| Term | Meaning |
|---|---|
| Strong consistency | Usually linearisable (ask!) |
| Eventual consistency | Equal sometime |
| Causal consistency | Cause before effect |
| Stale read | Outdated value |
| External consistency | Strict serializable, Google's word |
| CP / AP | Rather refuse / rather answer |
| PACELC | CAP plus latency in the normal case |
| Convergence | All copies reach the same state |
| Tunable consistency | Can be chosen per request |

## Exercises

1. Is it linearisable: write x=1 [0–5], read 0 [1–2], read 1 [3–4], read 0 [6–7]?
2. Strong or weak: (a) likes on a post, (b) stock level at purchase, (c) privacy setting "remove my ex-partner, then post a photo"?
3. A manager wants "always available, always consistent, worldwide, 5 ms". What do you say?

<details><summary>Answers</summary>

1. No. The last read begins after the end of the write, and must return 1.
2. (a) Weak. (b) Strong at purchase, weak in the display. (c) At least causal: anyone who sees the photo must also see the removal.
3. Light takes 28 ms from London to New York one way. Choose: outdated reads locally in 5 ms, or up-to-date ones in 80. And during a partition: answer or be right.

</details>

## Going deeper

- jepsen.io/consistency: a map of all models, with explanations.
- "Please stop calling databases CP or AP", Martin Kleppmann.
- "CAP Twelve Years Later", Eric Brewer.
- "Keeping CALM", Hellerstein and Alvaro.
