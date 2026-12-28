# Distributed transactions and sagas

Account A is on node 1, account B on node 2. Or: the order is in one service, the payment in another, the stock in a third. How do you get "all or nothing" across several machines?

First the question that saves the most work: **does it have to be distributed?** If both accounts can be on the same partition, or both tables in the same database, a normal transaction is enough.

## Two-phase commit

A **coordinator** asks the participants:

1. **Prepare**: "Can you?" Each writes everything to its log, holds the locks and answers "yes" (then it *must* be able to do it, even after a crash) or "no".
2. **Commit**: if all said yes, the coordinator writes the decision into its log and tells everyone. Otherwise it tells them to *abort*.

```rust
#[derive(Clone, Copy, PartialEq, Debug)]
enum State { Working, Prepared, Committed, Aborted }

struct Participant { name: &'static str, balance: i32, change: i32, state: State }

impl Participant {
    fn prepare(&mut self) -> bool {
        let ok = self.balance + self.change >= 0;
        self.state = if ok { State::Prepared } else { State::Aborted };
        ok
    }
    fn finish(&mut self, commit: bool) {
        if commit { self.balance += self.change; }
        self.state = if commit { State::Committed } else { State::Aborted };
    }
}

fn two_phase(parts: &mut [Participant], coordinator_dies: bool) {
    let all = parts.iter_mut().map(|p| p.prepare()).fold(true, |a, b| a & b);
    if coordinator_dies { return; }                     // nobody learns the decision
    for p in parts { p.finish(all); }
}

fn main() {
    for (amount, dies) in [(30, false), (500, false), (30, true)] {
        let part = |name, balance, change| Participant { name, balance, change, state: State::Working };
        let mut parts = [part("A", 100, -amount), part("B", 0, amount)];
        two_phase(&mut parts, dies);
        let line: Vec<_> = parts.iter().map(|p| format!("{} {:?} {}", p.name, p.state, p.balance)).collect();
        println!("move {amount:>3}: {}", line.join(" | "));
    }
}
```

```output
move  30: A Committed 70 | B Committed 30
move 500: A Aborted 100 | B Aborted 0
move  30: A Prepared 100 | B Prepared 0
```

The third line is the weakness. The coordinator dies between the phases. The participants have said "yes" and may now neither go on nor back. They hold their locks and **wait**, perhaps for hours. 2PC is *blocking*.

The modern solution: coordinator and participants are each a Raft group. Then none of them "dies" as long as a majority is alive. Spanner, CockroachDB and TiDB work like this: 2PC *over* consensus, with MVCC for the snapshots.

Between *different* systems (a database and a message queue), there is the old standard **XA**. It is rarely used, because it is slow and because one stuck participant blocks all others.

## Sagas

Between services, one usually does without isolation. A **saga** is a chain of local transactions. For each step there is a **compensation** that undoes its effect *in business terms*.

```text
create order -> reserve stock -> charge card -> book shipping
                                      X fails
cancel order <- release stock  <------+
```

A compensation is not a rollback. A mail that has been sent cannot be called back; you send a second one. A charge becomes a refund, and the customer sees both.

And since there is no isolation, others see intermediate states: an order "in progress". So show it openly, as a status.

Order the steps: first those that can fail and are easily undone, then the **point of no return**, then those that will surely succeed if repeated often enough.

Two ways to steer it:

- **Choreography**: each service reacts to events of the others. No central place, but nobody sees the entire course.
- **Orchestration**: one coordinator knows the steps. This is easier to understand and to watch. **Workflow engines** (Temporal, Step Functions) store each step, and continue after a crash exactly where they were. You write it like ordinary code.

## The double-write problem

The most frequent distributed mistake of all, and most don't even notice that it is one:

```text
database.save(order)
queue.publish("order created")        # crash just before here?
```

Order saved, nobody knows about it. The other way round: message sent, but no order. Two systems, no common transaction.

**Outbox**: write the message into a table of the *same* database, in the *same* transaction. A separate process reads this table and publishes. If it crashes, it repeats: at least once. The receiver has to be idempotent.

```python
import sqlite3
db = sqlite3.connect(":memory:", isolation_level=None)
db.executescript("""CREATE TABLE orders(id INTEGER PRIMARY KEY, item TEXT);
                    CREATE TABLE outbox(id INTEGER PRIMARY KEY, message TEXT, sent INT DEFAULT 0);""")

def create(item):
    with_both = ["BEGIN", ("INSERT INTO orders(item) VALUES (?)", (item,)),
                 ("INSERT INTO outbox(message) VALUES (?)", (f"created {item}",)), "COMMIT"]
    for step in with_both: db.execute(*([step] if isinstance(step, str) else step))

received, done = [], set()
def deliver(id, message):                                # the receiver removes duplicates
    if id not in done: done.add(id); received.append(message)

def relay(crash_after_sending=False):
    for id, message in db.execute("SELECT id, message FROM outbox WHERE NOT sent").fetchall():
        deliver(id, message)
        if crash_after_sending: return
        db.execute("UPDATE outbox SET sent = 1 WHERE id = ?", (id,))

create("tea"); create("cup")
relay(crash_after_sending=True)
relay()
print(received)
```

```output
['created tea', 'created cup']
```

Alternatively, **CDC** reads directly from the database's log.

## Calvin, or: agree on the order first

A different idea (FaunaDB): first agree on the *order* of all transactions, by consensus, and then everybody carries them out deterministically. No 2PC is needed. Condition: it must be known beforehand which data a transaction touches.

## How to choose

1. First choice: one database, one transaction.
2. Distributed SQL, if it really does not fit.
3. Outbox + idempotent receivers, between services.
4. Saga with a workflow engine, for processes of several steps.
5. 2PC/XA between different systems: only if there is no other way.

## Jargon you can now read

| Term | Meaning |
|---|---|
| 2PC, prepare, coordinator | Two-phase commit |
| In-doubt transaction | Prepared, decision unknown |
| Saga, compensation | Chain of local steps; undoing one |
| Choreography / orchestration | Reacting to each other / one leads |
| Outbox, inbox | Table of messages to send; of those processed |
| Dual write | Writing to two systems without protection |
| Durable execution | Code that continues after a crash |
| TCC | Try, confirm, cancel: with explicit reservation |

## Exercises

1. Why may a participant that has said "yes" not decide to abort after an hour?
2. Order the steps of a trip booking: hotel, flight (cannot be refunded), send confirmation, check credit card.
3. Your service writes to the database and then deletes the cache entry. Is that a double write?

<details><summary>Answers</summary>

1. The coordinator might have written "commit", and other participants have already done it.
2. Reserve the card, book the hotel (can be cancelled), flight (point of no return), then the confirmation (repeat until it works).
3. Yes. If it crashes in between, the cache is outdated for ever. So give every entry an expiry time as well.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapters 9 and 11.
- "Life beyond Distributed Transactions", Pat Helland.
- microservices.io for saga and outbox.
