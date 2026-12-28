# Why distributed systems are hard

A **distributed system** is several computers that are to look like one from outside. Leslie Lamport defined it differently: "one in which the failure of a computer you didn't even know existed can render your own computer unusable."

Why do it at all? Because one computer is not enough: too much load, too much data, users on several continents, or because the service must go on when a machine burns. If one computer *is* enough, take one. Everything in this part costs simplicity.

## What is different

On one computer, things either work or the whole thing crashes. In a distributed system there is **partial failure**: some parts work, others don't, and *nobody knows for certain which*.

You send a request and get no answer. What has happened?

1. The request was lost.
2. The other computer is down.
3. It is slow, and the answer is still coming.
4. It did everything, and the *answer* was lost.

**From outside, all four look the same.** This one fact is the source of nearly all difficulties in this part.

```rust
#[derive(Clone, Copy, Debug)]
enum Fate { Fine, RequestLost, ReplyLost }

struct Server { balance: i32, seen: Vec<u32> }

impl Server {
    fn withdraw(&mut self, amount: i32) { self.balance -= amount; }
    fn withdraw_once(&mut self, id: u32, amount: i32) {        // remembers what it has done
        if !self.seen.contains(&id) { self.seen.push(id); self.balance -= amount; }
    }
}

/// Repeats until an answer comes. `call` is what happens at the server.
fn retry(fates: &[Fate], server: &mut Server, call: impl Fn(&mut Server)) -> usize {
    for (i, fate) in fates.iter().enumerate() {
        if !matches!(fate, Fate::RequestLost) { call(server); }
        if matches!(fate, Fate::Fine) { return i + 1; }        // otherwise: silence, timeout
    }
    unreachable!("the network never recovered")
}

fn main() {
    let network = [Fate::RequestLost, Fate::ReplyLost, Fate::ReplyLost, Fate::Fine];
    let mut a = Server { balance: 100, seen: vec![] };
    let n = retry(&network, &mut a, |s| s.withdraw(10));
    println!("naive:      {n} attempts, balance {}", a.balance);
    let mut b = Server { balance: 100, seen: vec![] };
    retry(&network, &mut b, |s| s.withdraw_once(7, 10));
    println!("idempotent: {n} attempts, balance {}", b.balance);
}
```

```output
naive:      4 attempts, balance 70
idempotent: 4 attempts, balance 90
```

## Delivery guarantees

- **At most once**: send once, never repeat. Things may get lost.
- **At least once**: repeat until confirmed. Things may happen twice.
- **Exactly once** *delivery* is impossible over an unreliable network. What you can have is exactly-once **effect**: at least once + idempotent processing.

If a product promises "exactly once", ask where it removes the duplicates.

## The Two Generals

Two armies want to attack together. Messengers may be captured. A sends "at dawn". Did it arrive? B confirms. Did the *confirmation* arrive? A confirms the confirmation …

It is proven that **no finite number of messages gives certainty**. Two sides can never reach common certain knowledge over an unreliable line. In practice one lives with "sufficiently probable", and with procedures that repair things afterwards.

## Models

What do we assume? Proofs and algorithms hold only under their assumptions.

**Time**

- **Synchronous**: messages arrive within a known time. Unrealistic.
- **Asynchronous**: any delay is possible. Pessimistic.
- **Partially synchronous**: usually well-behaved, sometimes not, but it calms down again. Realistic.

**Faults**

- **Crash-stop**: a node fails and stays away.
- **Crash-recovery**: it comes back, with what was on its disk.
- **Byzantine**: it does anything, including lying. Matters if the participants do not trust each other (blockchains).

There are intermediate forms, and they hurt: a node that runs at a hundredth of its speed (**grey failure**), a network that lets through only one direction, a disk that returns wrong bytes.

## The unreliable failure detector

"Is node X dead?" You can only wait, and then *guess*. With a short timeout, you get false alarms, and a living node gets replaced. Then there are two that both believe they are in charge (**split brain**). With a long timeout, the outage is long.

What if the "dead" one was only paused, for a garbage collection of 40 seconds, and then goes on as if nothing had happened? It must be *impossible* for it to do damage. The method: each leadership gets a rising number, a **fencing token**, and the storage refuses anything with an older number.

## The FLP result

Fischer, Lynch and Paterson, 1985: in an *asynchronous* system in which even *one* node may crash, there is no algorithm that is guaranteed to reach agreement in finite time.

This doesn't mean that it is hopeless. Real algorithms (Raft, Paxos) are always *correct*, and come to an end *as soon as* the network calms down. In general, one divides:

- **Safety**: nothing bad ever happens. (Never two leaders in the same term.)
- **Liveness**: something good happens eventually. (A leader is found sometime.)

Good design: safety without any assumption about time, and liveness only if times are normal.

## Attitudes that help

- Expect that everything is repeated, delayed, swapped.
- With 1000 machines, something fails *daily*. Failure is a normal state, and not an exception.
- Prefer that which needs no agreement at all.
- Can you put the problem into a finished system (etcd, PostgreSQL, Kafka)? Do it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Node, cluster | One computer; a group |
| Partial failure | Some work, some don't |
| Network partition | Groups that cannot reach each other |
| Split brain | Two believe they are in charge |
| At-least-once, at-most-once | Possibly double; possibly not at all |
| Fencing token | Rising number that locks out old leaders |
| Safety, liveness | Never anything bad; sometime something good |
| Byzantine | Arbitrary, even malicious behaviour |
| Quorum | The number that must agree, usually a majority |

## Exercises

1. In a cluster of 1000 disks, each fails on average once in 50 years. How often does one fail?
2. A service holds a lock with a 30 s limit, is paused for 40 s, and then writes. What happens, and how do you prevent it?
3. Make idempotent: (a) "set the price to 5", (b) "raise the price by 1", (c) "send a mail".

<details><summary>Answers</summary>

1. 20 times a year, about every 18 days.
2. In the meantime someone else has got the lock, and both write. A fencing token, checked by the storage.
3. (a) It already is. (b) Give an ID and remember it, or "from version 7, set to 6". (c) Remember the ID before sending. It remains a small gap between sending and remembering; the mail server would have to join in.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapters 8 and 9. The best text on it.
- Martin Kleppmann's lecture series "Distributed Systems" (video, with a script).
- *Distributed Systems*, van Steen and Tanenbaum. Free online.
