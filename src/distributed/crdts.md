# CRDTs and local-first software

Two people edit the same document, one of them in an aeroplane. Afterwards both versions should become one, without a server deciding and without anything getting lost. **CRDTs** (conflict-free replicated data types) are data structures for which this *always* works, by mathematics.

## The condition

Let `merge(a, b)` combine two states. If it is

- **commutative**: merge(a, b) = merge(b, a),
- **associative**: the grouping does not matter,
- **idempotent**: merge(a, a) = a,

then it does not matter in what order, how often, and by what route the states arrive. In the end all are equal. (Mathematicians call it a semilattice. `max` and set union are the simplest examples.)

An ordinary counter fails: +1 at Ada, +1 at Bob, both have 6. Is it 6 or 7? You cannot tell from the numbers.

```rust
use std::collections::{BTreeMap, BTreeSet};

/// Everyone counts only in their own field. Merging: the maximum of each field.
#[derive(Clone, Default, Debug)]
struct Counter(BTreeMap<&'static str, u32>);
impl Counter {
    fn add(&mut self, who: &'static str, n: u32) { *self.0.entry(who).or_default() += n; }
    fn value(&self) -> u32 { self.0.values().sum() }
    fn merge(&mut self, other: &Self) {
        for (k, v) in &other.0 { let e = self.0.entry(k).or_default(); *e = (*e).max(*v); }
    }
}

/// A set where adding wins over a removal that did not know about it.
#[derive(Clone, Default, Debug)]
struct Set { added: BTreeSet<(&'static str, u32)>, removed: BTreeSet<(&'static str, u32)> }
impl Set {
    fn add(&mut self, item: &'static str, unique: u32) { self.added.insert((item, unique)); }
    fn remove(&mut self, item: &str) {             // removes only the tags seen here
        self.removed.extend(self.added.iter().filter(|(i, _)| *i == item));
    }
    fn merge(&mut self, o: &Self) { self.added.extend(&o.added); self.removed.extend(&o.removed); }
    fn items(&self) -> BTreeSet<&str> { self.added.difference(&self.removed).map(|(i, _)| *i).collect() }
}

fn main() {
    let mut ada = Counter::default(); ada.add("ada", 5);
    let mut bob = ada.clone();
    ada.add("ada", 1); bob.add("bob", 1);                    // both offline
    ada.merge(&bob); bob.merge(&ada); bob.merge(&ada);       // twice does no harm
    println!("{} {}", ada.value(), bob.value());

    let mut x = Set::default(); x.add("milk", 1); x.add("tea", 2);
    let mut y = x.clone();
    x.remove("milk");                                        // bought!
    y.add("milk", 3); y.remove("tea");                       // meanwhile: we need milk again
    x.merge(&y); y.merge(&x);
    println!("{:?} {}", x.items(), x.items() == y.items());
}
```

```output
7 7
{"milk"} true
```

## A collection

- **G-Counter** (only grows, above), **PN-Counter** (two of them: plus and minus).
- **LWW-Register**: value with a timestamp, the newest wins.
- **MV-Register**: keeps all concurrent values and lets someone choose.
- **OR-Set** (above): add wins.
- **Maps**: a CRDT for each key. So JSON becomes possible.
- **Sequences**: the hard one, for text.

"No conflict" means that all get the *same* result. Not that it is the *desired* one. If both write the title at the same time, one version wins. And rules over the whole ("the balance never falls below 0", "at most 100 tickets") cannot be kept by CRDTs, because that needs coordination.

## Text

"Insert at position 5" is meaningless if somebody else inserts at position 2 at the same time. The solution: give each *character* a permanent ID and say "insert after character X". Deleted ones stay as tombstones. For several characters at the same place, a rule over the IDs decides. (RGA, YATA in **Yjs**, **Automerge**, Fugue.)

The older way, **operational transformation** (Google Docs): position 5 is *converted* to 6, because somebody inserted before it. It needs a server that fixes the order, and it is notoriously hard to get right.

The cost was long the metadata: 16 bytes and more per character. By storing runs instead of single characters (one typically types in one go), it drops to a fraction.

## Local-first

Cloud applications: your data is at the provider. If the network is gone, or the company, so is your work. **Local-first** (Ink & Switch, 2019) turns this around: the *local* copy is the real one, and the server is just one more participant that happens to be always on.

- It responds immediately, because nobody waits for the network.
- Works offline.
- Still there if the provider gives up.

Hard are: permissions (who may take part, and how do you withdraw it?), changing the schema while old versions are out there, partial synchronisation of large data, and deleting for real.

A practical middle way for many applications: a **sync engine** with a server as an authority. The client keeps a local copy, applies changes at once, and *rebases* them on the server's order when it arrives (Linear, Figma, Replicache, Zero). Simpler than CRDTs, and rules can be enforced on the server.

## Gossip

How do changes spread without a centre? Like a rumour: each node regularly tells some random others what it knows. After about \\( \log n \\) rounds, everyone knows it. There is no single point of failure. Cassandra, Consul (**SWIM**) and others use it to keep track of who is alive.

```rust
fn main() {
    let mut seed = 7u64;
    let mut random = |n: usize| {
        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
        (seed % n as u64) as usize
    };
    for n in [100, 10_000] {
        let (mut knows, mut rounds) = (vec![false; n], 0);
        knows[0] = true;
        while !knows.iter().all(|&k| k) {
            let telling: Vec<usize> = (0..n).filter(|&i| knows[i]).collect();
            for _ in telling { knows[random(n)] = true; }
            rounds += 1;
        }
        println!("{n:>6} nodes: {rounds} rounds");
    }
}
```

```output
   100 nodes: 12 rounds
 10000 nodes: 25 rounds
```

## Jargon you can now read

| Term | Meaning |
|---|---|
| CRDT | Data type that always merges |
| State-based / op-based | Send states / single operations |
| Strong eventual consistency | Same messages received, same state |
| Tombstone | Remains of something deleted |
| OT | Operational transformation |
| Gossip, epidemic protocol | Spreading like a rumour |
| Sync engine | Keeps the local copy and server in line |
| Presence, awareness | Who is there, where is their cursor |

## Exercises

1. Why does the counter not simply merge by adding?
2. A to-do list with the order changeable by dragging. Which CRDTs?
3. Seat reservation for a theatre with CRDTs?

<details><summary>Answers</summary>

1. Adding is not idempotent: if the same message arrives twice, it is counted twice.
2. An OR-Set of entries, an LWW register for text and "done" each, and for the order a fraction between the neighbours (**fractional indexing**), also as LWW.
3. No. "One seat, one person" needs coordination.

</details>

## Going deeper

- "Local-first software", Kleppmann et al. (website).
- crdt.tech for papers and implementations.
- "Conflict-Free Replicated Data Types", Shapiro et al.
- "How Figma's multiplayer technology works" (blog).
