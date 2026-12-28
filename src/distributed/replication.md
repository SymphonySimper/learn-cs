# Replication

Keep the same data on several machines. There are three reasons: survive failures, serve more readers, be closer to users. If the data never changed, it would be trivial: copy it. All the difficulty lies in **changes**.

## One leader

This is the usual form. One node is the **leader** (primary) and accepts all writes. It sends its log to the **followers** (replicas), which apply it in the same order. Anyone can serve reads.

**Synchronous**: the leader waits until a follower has it. Nothing gets lost if the leader dies. But if the follower is slow, everything is slow.

**Asynchronous**: the leader confirms at once. Fast. If it dies, the last changes are gone, although they were *confirmed*.

**Semi-synchronous**: one follower synchronous, the others not. This is a frequent compromise.

## Replication lag

Followers are behind: usually milliseconds, under load minutes. This leads to strange effects:

- **You don't see your own change.** You write a comment (leader), the page loads anew (follower), and it is gone. Remedy, **read your writes**: after writing, read from the leader for a while, or send along the log position and wait until the follower has reached it.
- **Time runs backwards.** First request to a current follower, second to one that is behind. Remedy, **monotonic reads**: always the same follower for a user.
- You see the **answer before the question**. The remedy is called **consistent prefix**.

```rust
struct Node { applied: usize }
struct Cluster { log: Vec<(&'static str, i32)>, followers: Vec<Node> }

impl Cluster {
    fn write(&mut self, key: &'static str, value: i32) -> usize {
        self.log.push((key, value));
        self.log.len()                                   // position: a "ticket"
    }
    fn read(&self, node: usize, key: &str) -> Option<i32> {
        self.log[..self.followers[node].applied].iter().rev().find(|e| e.0 == key).map(|e| e.1)
    }
    /// Picks a follower that has seen at least `ticket`, else the leader.
    fn read_after(&self, key: &str, ticket: usize) -> (String, Option<i32>) {
        match self.followers.iter().position(|f| f.applied >= ticket) {
            Some(i) => (format!("follower {i}"), self.read(i, key)),
            None => ("leader".into(), self.log.iter().rev().find(|e| e.0 == key).map(|e| e.1)),
        }
    }
}

fn main() {
    let mut c = Cluster { log: vec![], followers: vec![Node { applied: 0 }, Node { applied: 0 }] };
    c.write("x", 1);
    for f in &mut c.followers { f.applied = 1; }
    let ticket = c.write("x", 2);                        // not replicated yet
    println!("follower 0 says {:?}", c.read(0, "x"));
    println!("with ticket: {:?}", c.read_after("x", ticket));
    c.followers[1].applied = 2;
    println!("later:       {:?}", c.read_after("x", ticket));
}
```

```output
follower 0 says Some(1)
with ticket: ("leader", Some(2))
later:       ("follower 1", Some(2))
```

## Failover

The leader is dead. What happens now?

1. **Notice** it (timeout, so guess).
2. **Choose** the follower that is furthest ahead.
3. **Redirect** all writers.
4. Prevent the old one from continuing if it comes back.

Each step has brought down well-known companies. In 2012, GitHub promoted a MySQL follower that was behind. It assigned numbers anew that had already been used, and these also stood in Redis, so that some users saw private data of others. In 2018, a network interruption of 43 *seconds* caused 24 hours of cleaning up.

Automatic failover needs **consensus** (chapter after next), so that there is never more than one leader. Use tested tools (Patroni, managed databases) and rehearse it.

## What is replicated?

- **Statements**: "UPDATE … SET t = now()" gives different results. Bad.
- **WAL, physical**: exact, but both sides need the same version.
- **Rows, logical**: "row 5 is now …". Also allows different versions, and other systems as receivers.

## Several leaders

One leader per region, or per device: your phone's calendar works offline, so it is a leader itself. Writing is fast everywhere. In return there are **conflicts**: both change the same row.

What to do about them:

- **Avoid**: each record has one home region.
- **LWW**: simple, loses data.
- **Keep both** and let the application or the user decide (as Git does).
- **CRDTs**: data types that always merge without conflict. They have a chapter of their own.

If you can, avoid several leaders.

## No leader

Dynamo style (Cassandra, ScyllaDB): the client writes to *several* nodes and reads from *several*.

With \\( N \\) copies, \\( W \\) confirmations for writing and \\( R \\) answers for reading: if

\\[ W + R > N \\]

then the two sets overlap, and at least one of those asked knows the newest value. The usual values are N=3, W=2, R=2. One node may be missing, and everything goes on, without failover.

How a node that was away catches up:

- **Read repair**: a reader that notices an old value corrects it.
- **Hinted handoff**: a neighbour keeps the messages for it.
- **Anti-entropy**: compare in the background, with Merkle trees, so that only the differing parts are transferred.

Do not overrate quorums. Even with \\( W+R>N \\), there are cases with outdated or seemingly retreating values: a write that failed half-way, two at the same time, "sloppy quorums". It is *not* the same as linearisable (next chapter).

## Chain replication

A clever alternative puts the nodes in a chain. You write at the head, each node passes it along, and the tail confirms. You read at the tail, because everything there has been stored by all. This is simple and strongly consistent, and has a high throughput. A central controller repairs the chain. It is used in storage systems.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Leader/follower, primary/replica | Accepts writes; copies |
| Replication lag | How far behind |
| Failover, promotion | Change of leader |
| Hot / warm / cold standby | Ready at once; soon; only after setting up |
| Active-active, active-passive | Several accept writes; only one |
| Quorum (N, R, W) | How many must answer |
| Read repair, anti-entropy | Ways of catching up |
| Hinted handoff | Keeping messages for an absent node |

## Exercises

1. N = 5. What do W=5/R=1, W=1/R=5 and W=3/R=3 mean?
2. You have one leader and two asynchronous followers, and move the reads to the followers. Which pages of a shop should *still* read from the leader?
3. Why is an odd number of nodes usual?

<details><summary>Answers</summary>

1. Fast reading, but one failed node blocks all writing. The reverse. Balanced: two may fail.
2. Those directly after the user's own change (basket, order confirmation, profile), and everything on which a write decision is based (stock at purchase).
3. For majorities, 4 nodes tolerate one failure just like 3, so the fourth brings nothing.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapter 5.
- "Dynamo: Amazon's Highly Available Key-value Store" (paper).
- GitHub's report on the incident of 21 October 2018.
