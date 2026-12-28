# Time and ordering

"Which happened first?" On one computer you look at the clock. With two, there are two clocks, and they do not agree. This chapter shows how far one gets with clocks, and how one does without them.

## Physical clocks

A quartz drifts by about 10 to 50 millionths: several seconds a day at worst. **NTP** compares with a time server and guesses the travel time as half the RTT. On the internet that gives some milliseconds of accuracy, in a data centre less than one.

Consequences:

- Two clocks **never** show exactly the same.
- A clock can jump **backwards** when it is corrected.
- Some days have a **leap second**.

Every operating system therefore has two clocks:

- **Wall clock** (`SystemTime`): what time is it? May jump.
- **Monotonic clock** (`Instant`): how much time has passed? Only moves forward, but has no meaning on other machines.

**Measure durations only with the monotonic clock.** Code with `now() - start` on the wall clock has a bug that shows up twice a year.

## The danger: last write wins

Two nodes accept changes to the same entry. To merge, take the one with the later timestamp (**last write wins**, LWW). If B's clock is 5 seconds slow, B's changes disappear without a trace, although they came *later*. Cassandra works that way. You have to know that.

## Order without clocks

Lamport, 1978: often we don't need the *time* at all, but only the **order of cause and effect**.

**Happened-before**, \\( a \to b \\), holds if

1. a and b are on the same node, and a came first, or
2. a is the sending and b the receipt of the same message, or
3. there is a chain of such steps.

If neither \\( a \to b \\) nor \\( b \to a \\), they are **concurrent**: neither can have known of the other. That is not "at the same time", but "independent".

It is a *partial* order, as in the maths part.

## Lamport clocks

Each node has a counter. Add one for each event. Send the counter along with each message. On receipt, set it to `max(own, received) + 1`.

Then: \\( a \to b \\) implies \\( L(a) < L(b) \\). Not the reverse: a smaller number does not say that there is a connection. With the node number as a tie-breaker, this gives a *total* order on which everyone agrees, even if it is arbitrary for concurrent events.

## Vector clocks

To *recognise* concurrency, each node remembers a counter for *every* node.

```rust
use std::cmp::Ordering;

type Clock = [u32; 3];

fn tick(mut c: Clock, node: usize) -> Clock { c[node] += 1; c }
fn receive(own: Clock, other: Clock, node: usize) -> Clock {
    tick(std::array::from_fn(|i| own[i].max(other[i])), node)
}
/// None means concurrent.
fn compare(a: Clock, b: Clock) -> Option<Ordering> {
    let (le, ge) = ((0..3).all(|i| a[i] <= b[i]), (0..3).all(|i| a[i] >= b[i]));
    match (le, ge) {
        (true, true) => Some(Ordering::Equal),
        (true, false) => Some(Ordering::Less),
        (false, true) => Some(Ordering::Greater),
        (false, false) => None,
    }
}

fn main() {
    let ada = tick([0; 3], 0);                 // Ada writes: "Lunch?"
    let bob = receive([0; 3], ada, 1);         // Bob gets it and answers: "Yes!"
    let cleo = tick([0; 3], 2);                // Cleo writes without having seen anything
    println!("ada {ada:?}  bob {bob:?}  cleo {cleo:?}");
    println!("ada, bob:  {:?}", compare(ada, bob));
    println!("bob, cleo: {:?}", compare(bob, cleo));
    let merged = receive(bob, cleo, 1);
    println!("after merging {merged:?}: {:?}", compare(cleo, merged));
}
```

```output
ada [1, 0, 0]  bob [1, 1, 0]  cleo [0, 0, 1]
ada, bob:  Some(Less)
bob, cleo: None
after merging [1, 2, 1]: Some(Less)
```

If Bob's answer arrives at Cleo's before Ada's question, Cleo's computer can see from the clock that something is missing, and wait (**causal delivery**).

In databases: two versions of a shopping cart. If one is older, throw it away. If they are concurrent, there is a real conflict, and both must be kept or merged. This is what **version vectors** are for.

The price: the clock grows with the number of nodes.

## Hybrid clocks

**HLC** (hybrid logical clock) combines: a physical timestamp plus a small counter. It stays close to the real time *and* respects cause and effect. CockroachDB and MongoDB use it.

## Google's way: admit the uncertainty

Spanner's **TrueTime** does not say "it is 12:00:00.000", but "it is *between* 11:59:59.997 and 12:00:00.003". GPS receivers and atomic clocks in each data centre keep the interval at a few milliseconds.

When committing, a transaction takes the upper end as its timestamp and **waits until this moment has certainly passed**. So the order of timestamps is the true order, worldwide. Uncertainty is converted into waiting time. AWS now offers clocks accurate to microseconds, so that others can do this too.

## Unique, sortable IDs

A common practical need: IDs that many nodes generate without agreement, and that are roughly sorted by time.

```text
Snowflake:  | 41 bits milliseconds | 10 bits node | 12 bits counter |   = 64 bits
UUIDv7:     | 48 bits milliseconds | 74 bits random (+ version) |       = 128 bits
```

"Roughly", because of the clocks. Do not rely on ID order being the order of events.

## A snapshot of the whole

How do you photograph the state of a running system without stopping it? You can't take a picture everywhere at the same moment. **Chandy–Lamport**: a node saves its state and sends a *marker* on all lines. Each node that gets a marker for the first time does the same, and records what still arrives on the other lines before their markers. The result is a **consistent cut**: perhaps never a true moment, but a possible one, without effects that lack their cause. Apache Flink takes its backups like this.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Clock skew, drift | Difference between clocks; its growth |
| NTP, PTP | Protocols for setting clocks |
| Monotonic clock | Only forward, for durations |
| Happened-before, causality | Order by possible influence |
| Concurrent | Independent of each other |
| Lamport / vector clock | One counter / one per node |
| LWW | The last timestamp wins; loses data |
| HLC, TrueTime | Mixed clock; clock with an interval |
| Consistent cut | A contradiction-free snapshot |

## Exercises

1. Three events with vector clocks [2,1,0], [2,2,0], [1,0,3]. Which are concurrent?
2. Logs from ten machines are sorted by time, and an answer appears before its question. Why, and what helps?
3. Why is `if now() < lease_end { write() }` not safe?

<details><summary>Answers</summary>

1. The first is before the second. The third is concurrent with both.
2. The clocks differ by more than the message took. Pass a trace ID and parent ID along (tracing), and sort by cause.
3. Between the check and the write, the process may be paused for any length of time. And the clocks of holder and issuer differ. A fencing token is needed.

</details>

## Going deeper

- "Time, Clocks, and the Ordering of Events in a Distributed System", Leslie Lamport, 1978. Among the most quoted papers in the field, and readable.
- "Falsehoods programmers believe about time" (list).
- "Spanner: Google's Globally-Distributed Database" (paper).
