# Partitioning and consistent hashing

Replication puts the *same* on several machines. **Partitioning** (sharding) puts *different things* on each: when the data or the write load no longer fits on one. Usually both together: 100 partitions, each three times.

## By range

A–F on node 1, G–M on node 2, … Like an encyclopedia.

- Good: range queries touch few nodes.
- Bad: **hot spots**. If the key is a time, *everything* new goes to the last node.

Partitions that get too large are split, as in a B-tree. (Bigtable, HBase, CockroachDB and TiKV do this.)

## By hash

`hash(key) mod N`. Evenly distributed, range queries impossible. And there is a catch: what happens if a node is added?

```rust
use std::collections::BTreeMap;

/// FNV-1a with a final mix, good enough for a demonstration.
fn hash(s: &str) -> u64 {
    let mut h = s.bytes().fold(0xcbf29ce484222325, |h, b| (h ^ b as u64).wrapping_mul(0x100000001b3));
    h ^= h >> 33; h = h.wrapping_mul(0xff51afd7ed558ccd); h ^ h >> 33
}

struct Ring(BTreeMap<u64, usize>);
impl Ring {
    fn new(nodes: usize, points: usize) -> Self {
        Ring((0..nodes).flat_map(|n| (0..points).map(move |p| (hash(&format!("node{n}#{p}")), n))).collect())
    }
    /// The first point clockwise from the key.
    fn owner(&self, key: &str) -> usize {
        *self.0.range(hash(key)..).next().or(self.0.iter().next()).unwrap().1
    }
}

fn main() {
    let keys: Vec<String> = (0..100_000).map(|i| format!("user{i}")).collect();
    let moved = |a: &dyn Fn(&str) -> usize, b: &dyn Fn(&str) -> usize|
        keys.iter().filter(|k| a(k) != b(k)).count() as f64 / 1000.0;

    println!("mod N, 10 -> 11 nodes: {:.0}% of keys move",
             moved(&|k| (hash(k) % 10) as usize, &|k| (hash(k) % 11) as usize));
    for points in [1, 100] {
        let (old, new) = (Ring::new(10, points), Ring::new(11, points));
        let mut load = [0; 10];
        for k in &keys { load[old.owner(k)] += 1; }
        println!("ring, {points:>3} points each: {:.0}% move, load {} to {}",
                 moved(&|k| old.owner(k), &|k| new.owner(k)),
                 load.iter().min().unwrap(), load.iter().max().unwrap());
    }
}
```

```output
mod N, 10 -> 11 nodes: 91% of keys move
ring,   1 points each: 3% move, load 2241 to 18563
ring, 100 points each: 9% move, load 8968 to 10949
```

## Consistent hashing

Imagine the hash values as a **ring**. Nodes and keys both get a place on it. A key belongs to the next node clockwise. If a node is added, it takes over only one section from its neighbour. Ideal is \\( 1/N \\), and that is nearly what you see.

With one point per node, the sections are very uneven. So each gets many **virtual nodes**. This also has the effect that, if one fails, its load is distributed over *all* others and not only on the neighbour.

Copies: the next three *different* nodes on the ring.

Alternatives: **rendezvous hashing** (for each key, compute `hash(key, node)` for all nodes; the largest wins; simple, no ring), **jump hash** (without memory, if nodes are only added at the end).

## A fixed number of partitions

In practice something simpler is often used: right at the beginning, create *many* partitions, say 4096. `hash(key) mod 4096` never changes. A table says which partition lies on which node. To balance, move whole partitions. (Kafka, Elasticsearch, Redis Cluster with 16,384 slots, Citus.)

## Who knows where?

1. The client asks any node, and that passes it on (Cassandra).
2. A **router** in front (mongos, Vitess).
3. The client has the table itself (Kafka).

The table itself must be reliable: usually in a consensus system.

## Hot keys

Hashing distributes *keys*, not *load*. One celebrity with 100 million followers is one key. Remedies:

- Caching in front of it.
- Splitting the key: `likes:42:0` to `likes:42:9`, choose at random when writing, add up when reading.
- Treating the few large ones differently (as with Twitter's timeline, in the backend part).

## Choosing the key

This is the most important decision, and it is hard to change afterwards. A good partition key has these properties:

1. It occurs in almost **every query**, so that only one node is asked.
2. It has **many different** values.
3. It distributes the **load** evenly.
4. It keeps together what belongs together in a transaction.

For a business application, `customer_id` is usually right (**tenant**). `created_at` nearly never is.

What does not follow the key becomes expensive:

- **Queries without the key** go to all nodes. You wait for the slowest.
- **Joins** across partitions. Small tables (countries, currencies) are copied to all nodes.
- **Secondary indexes**: *local* (each node indexes its own; reading asks all) or *global* (partitioned by the indexed value; writing touches several nodes).
- **Uniqueness** and transactions beyond a partition.

## Moving while it is running

**Resharding** in several steps: copy the snapshot, apply the changes since from the log, briefly stop writing and switch, delete the old. It is the same pattern as for schema migrations. *Not* fully automatic: a node that is only slow gets declared dead, moving its data creates load, others get slow …

## When?

Do it as late as possible. There is much to try before that: better indexes, a larger machine (128 cores and 4 TB of memory can be rented), read replicas, archiving old data, or moving one table to its own database. Many well-known companies ran on one PostgreSQL machine for years.

But think early about *which* key it would be, and carry `customer_id` in every table.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Shard, partition, region, tablet | A piece of the data |
| Rebalancing, resharding | Redistributing |
| Skew, hot spot, hot key | Uneven load |
| Consistent hashing, vnode | The ring; virtual nodes on it |
| Shard key | By which it is divided |
| Scatter/gather, fan-out | Ask all and collect |
| Co-location | Related things on the same node |
| Tenant, noisy neighbour | A customer in the shared system; one who takes too much |

## Exercises

1. With `mod N`, from N to N+1 nodes: what fraction stays in place?
2. A chat application: partition by `user_id`, `room_id` or `message_id`?
3. A cache cluster of 10 nodes with `mod N` loses one node. What happens to the database behind it?

<details><summary>Answers</summary>

1. About 1/(N+1). For 10 → 11, 9% stay and 91% move.
2. `room_id`: messages of a room are read together. The list of a user's rooms is stored a second time by `user_id`. Watch out for gigantic rooms.
3. 90% of the entries are suddenly looked for on the wrong node. All these requests hit the database at once. With the ring it would be 10%.

</details>

## Going deeper

- *Designing Data-Intensive Applications*, chapter 6.
- "Consistent Hashing and Random Trees", Karger et al. (paper): the origin of Akamai.
- "Herding elephants: Lessons learned from sharding Postgres at Notion" (blog).
