# Messaging, logs and stream processing

Services that call each other directly depend on each other: if B is down, A cannot go on. A **message broker** in between decouples them. A puts a message there and goes on. B gets it when it is ready.

## Two kinds

**Queue** (RabbitMQ, SQS). Each message goes to *one* of several workers. Once confirmed, it is deleted. For *tasks*: "convert this video".

**Log** (Kafka, Redpanda, Pulsar). This is an append-only file. Messages *stay* (for days, or for ever), and each reader remembers how far it has got (**offset**). So many independent readers are possible. Use it for *events*: "order 17 was paid".

```rust
use std::collections::HashMap;

#[derive(Default)]
struct Topic { partitions: Vec<Vec<(String, String)>>, offsets: HashMap<(String, usize), usize> }

impl Topic {
    fn new(n: usize) -> Self { Topic { partitions: vec![vec![]; n], ..Default::default() } }
    fn publish(&mut self, key: &str, value: &str) {
        let p = key.bytes().map(usize::from).sum::<usize>() % self.partitions.len();
        self.partitions[p].push((key.into(), value.into()));       // same key, same partition
    }
    fn poll(&self, group: &str, p: usize) -> &[(String, String)] {
        &self.partitions[p][*self.offsets.get(&(group.into(), p)).unwrap_or(&0)..]
    }
    fn commit(&mut self, group: &str, p: usize, n: usize) {
        *self.offsets.entry((group.into(), p)).or_default() += n;
    }
}

fn main() {
    let mut t = Topic::new(2);
    for (k, v) in [("ann", "created"), ("bea", "created"), ("ann", "paid"), ("ann", "shipped")] {
        t.publish(k, v);
    }
    for p in 0..2 { println!("partition {p}: {:?}", t.partitions[p]); }
    println!("mail reads  {:?}", t.poll("mail", 1).iter().map(|m| &m.1).collect::<Vec<_>>());
    t.commit("mail", 1, 2);                                        // then it crashes
    println!("mail resumes {:?}", t.poll("mail", 1).iter().map(|m| &m.1).collect::<Vec<_>>());
    println!("stats, a new group, sees all {}", t.poll("stats", 1).len());
}
```

```output
partition 0: [("bea", "created")]
partition 1: [("ann", "created"), ("ann", "paid"), ("ann", "shipped")]
mail reads  ["created", "paid", "shipped"]
mail resumes ["shipped"]
stats, a new group, sees all 3
```

**Order** exists only *within a partition*. So take as key what must stay in order: the order number, the customer. Within a **consumer group**, each partition belongs to exactly one member. With 12 partitions, at most 12 members work in parallel.

## Things that go wrong

- **Commit before or after?** If you confirm the offset *before* processing, each message is processed at most once. If you confirm it *after*, it is processed at least once. Take the second, and process idempotently.
- **Poison message**: one message always crashes the worker, and everything behind it waits. After n attempts, put it into a **dead letter queue**, and set off an alarm.
- **Lag**: consumers are too slow, and the backlog grows. This is *the* number to watch.
- **A queue does not solve overload.** It only moves it. If more comes in than goes out on average, it grows without limit. It helps against *peaks*.
- **Schema**: messages live for long and have many readers. Only add fields, never change their meaning. A **schema registry** checks that.

## Stream processing

Batch: "compute yesterday's turnover". Stream: "keep the turnover up to date continuously". The data never ends.

Simple steps (`filter`, `map`) are easy. With memory it gets interesting: sums over windows of time.

**Event time and processing time.** A phone was in a tunnel, and sends events from 14:03 at 14:20. They belong in the window of 14:00–14:05, which was finished long ago. When may you close a window?

A **watermark** says: "I believe that nothing older than T will come now". If it comes too early, late events get lost. If it comes too late, results take long. A usual compromise is to output early, and correct later.

```python
from collections import defaultdict

def windows(events, size=10, allowed_lateness=5):
    open_, watermark = defaultdict(int), 0
    for time, value in events:                       # in order of arrival, not of time
        if time < watermark - watermark % size and time // size * size not in open_:
            yield f"too late: t={time}"; continue
        open_[time // size * size] += value
        watermark = max(watermark, time - allowed_lateness)
        for start in sorted(w for w in open_ if w + size <= watermark):
            yield f"window {start}-{start + size}: {open_.pop(start)}"

for line in windows([(1, 5), (4, 5), (12, 1), (8, 5), (16, 1), (3, 5), (26, 2)]): print(line)
```

```output
window 0-10: 15
too late: t=3
window 10-20: 2
```

The event of t=8 came after that of t=12 and was still counted. The one of t=3 came too late.

Kinds of window: **tumbling** (0–5, 5–10), **sliding** (last 5 minutes, at every moment), **session** (as long as pauses are under 30 minutes).

**Joins** between streams need a time limit ("payment within an hour of the order"), or else all has to be kept for ever.

**State**: Flink and Kafka Streams keep it locally in RocksDB, and save it regularly with Chandy–Lamport snapshots.

## Tables and streams are two sides of one thing

A table is the *result* of all changes. A stream is the *list* of changes. Each can be made from the other. From this follow:

- **Event sourcing**: store *only* events, and compute the state from them. Complete history, "how was it on Tuesday?" is possible, and new views can be computed afterwards. The price: old event formats have to remain readable for ever, and deleting (data protection) is difficult. Use it where history is *part of the matter* (accounting), and not everywhere.
- **CQRS**: separate models for writing and reading. Writing in normal form, and from it, by a stream, tables made for reading.
- **Log compaction**: per key, keep only the newest. Then the log is as large as the table.

## Which one?

Not many tasks? A table with `FOR UPDATE SKIP LOCKED` in PostgreSQL is a perfectly good queue. Task distribution at large scale: RabbitMQ, SQS. Many readers of the same events, replay, great volume: Kafka.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Broker, producer, consumer | Mediator, sender, receiver |
| Topic, partition, offset | Named stream; part of it; position |
| Consumer group, rebalance | Sharing the partitions; redistributing |
| Ack, visibility timeout | Confirmation; how long a message is hidden from others |
| DLQ | Place for messages that cannot be processed |
| Watermark, lateness | Estimate of how complete it is |
| Backpressure | The receiver slows the sender |
| Event sourcing, CQRS | Events as the truth; separate reading and writing |
| Fan-out | One message to many receivers |

## Exercises

1. A topic has 6 partitions, and a group has 8 consumers. How many work?
2. "Order cancelled" is processed before "order created". How can that happen, although both are in Kafka?
3. 1000 messages/s come in, a worker manages 80/s. How many workers? What if there was an outage of an hour that should be caught up within an hour?

<details><summary>Answers</summary>

1. Six. Two wait as a reserve.
2. Different keys, so different partitions. Or two topics.
3. 13. For catching up, 2000/s: 25.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapter 11.
- "Streaming 101" and "102", Tyler Akidau.
- "Turning the database inside-out", Martin Kleppmann.
