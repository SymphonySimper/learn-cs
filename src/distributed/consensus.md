# Consensus: Paxos and Raft

Several nodes are to agree on *one* thing, although some fail and messages get lost. Who is the leader? Which entry comes next? This is **consensus**, the heart of every reliable distributed system.

## The requirements

- **Agreement**: no two nodes decide differently.
- **Validity**: what is decided was proposed by someone.
- **Termination**: at some point a decision is made (if the network calms down, see FLP).

## The trick: majorities

**Two majorities of the same group always have a common member.** With 5 nodes, any 3 and any other 3 overlap in at least one. So if a majority has confirmed something, every later majority contains someone who knows about it.

So you need \\( 2f + 1 \\) nodes to survive \\( f \\) failures: 3 tolerate one, 5 tolerate two. In a partition, at most one side has a majority. Split brain is ruled out by arithmetic.

## The replicated log

What is agreed on is usually not a single value but a **sequence**: entry 1, entry 2, … If all nodes begin with the same state and carry out the same deterministic commands in the same order, all have the same state. This is called **state machine replication**. So you can make *any* deterministic program fault-tolerant.

## Raft

**Paxos** (Lamport, 1989) was the first, and is famous for being hard to understand. **Raft** (Ongaro and Ousterhout, 2014) was designed expressly to be understandable. Three parts:

### 1. Choosing a leader

Time is divided into numbered **terms**. Each node is a *follower*, *candidate* or *leader*.

- The leader regularly sends **heartbeats**.
- If a follower hears nothing for a random time (150–300 ms), it raises the term, becomes a candidate, votes for itself, and asks for votes.
- Each node gives **one** vote per term, and only to someone whose log is **at least as up to date** as its own.
- A majority: you are the leader. Nobody has one: random wait, new term.

One vote per term + majority = at most one leader per term. The randomness makes ties rare.

### 2. Copying the log

The leader appends a command to its log and sends it to all. If a **majority** has it stored, it is **committed**: decided for ever. The leader executes it and answers the client.

With each message the leader sends the index and term of the *previous* entry. If that does not match, the follower refuses, and the leader goes one step back until it matches. Then the follower's differing rest is overwritten.

### 3. Why nothing gets lost

A committed entry is on a majority. A new leader needs votes from a majority. These overlap: at least one voter has the entry, and it votes only for somebody whose log is at least as current. So **every new leader has all committed entries.**

A model that shows the election rule at work:

```rust
#[derive(Clone, Debug)]
struct Node { term: u32, voted_for: Option<usize>, log: Vec<(u32, &'static str)>, up: bool }

fn key(log: &[(u32, &str)]) -> (u32, usize) { (log.last().map_or(0, |e| e.0), log.len()) }

/// Node `c` stands for election. Returns the votes it gets.
fn elect(nodes: &mut [Node], c: usize) -> usize {
    nodes[c].term += 1;
    let (term, candidate) = (nodes[c].term, key(&nodes[c].log));
    let mut votes = 0;
    for (i, n) in nodes.iter_mut().enumerate().filter(|(_, n)| n.up) {
        if term > n.term { n.term = term; n.voted_for = None; }
        let free = n.term == term && n.voted_for.is_none_or(|v| v == c);
        if free && candidate >= key(&n.log) { n.voted_for = Some(c); votes += 1; }
        else { println!("   node {i} refuses node {c}"); }
    }
    votes
}

fn main() {
    let node = |log: &[(u32, &'static str)]| Node { term: 1, voted_for: None, log: log.to_vec(), up: true };
    let full = [(1, "a"), (1, "b")];
    // "b" is on a majority (0, 1, 2), so it is committed. Then the leader, node 0, dies.
    let mut nodes = [node(&full), node(&full), node(&full), node(&full[..1]), node(&full[..1])];
    nodes[0].up = false;
    for candidate in [4, 2] {
        let votes = elect(&mut nodes, candidate);
        println!("node {candidate}: {votes} of 5 votes, {}", if votes >= 3 { "leader" } else { "not enough" });
    }
}
```

```output
   node 1 refuses node 4
   node 2 refuses node 4
node 4: 2 of 5 votes, not enough
node 2: 4 of 5 votes, leader
```

Node 4 lacks `b`. It cannot win, whatever it does.

A subtle point (figure 8 in the paper): a leader may regard entries of *earlier* terms as committed only once an entry of its *own* term is on a majority.

### Reading

May the leader simply answer reads? It might have been voted out without knowing. So either ask a majority before each read, or hold a **lease**: "nobody else will become leader for the next 200 ms", which rests on clocks.

**Snapshots** cut off the log. Changes in membership go one node at a time, or through an intermediate stage in which both majorities are required.

## Paxos in brief

For *one* value: (1) A proposer asks with a number n: "Promise not to accept anything smaller than n. Have you accepted something already?" (2) If a majority promises, it proposes. If one of them had already accepted a value, it must take over **that one** (the one with the highest number). That is the entire secret: a new proposer first finds out whether something might already be decided, and finishes it. **Multi-Paxos** keeps the same leader and saves phase 1 for further entries. Then it is nearly the same as Raft.

## Costs

Each decision: at least one round trip to a majority, plus an `fsync`. Within a data centre about 1 ms, across continents 50–150 ms. **More nodes make it slower**, not faster: usually 3 or 5, never 100.

So use consensus for little, important data: who is the leader, configuration, locks, metadata. The large data flows alongside it. Or: many small Raft groups, one for each piece of data (**multi-Raft**: CockroachDB, TiKV).

## Do not build it yourself

**etcd**, **ZooKeeper** and **Consul** offer it ready to use: a small, strongly consistent key–value store with leases and notifications. Kubernetes keeps everything in etcd.

## Byzantine

If nodes may *lie*, you need \\( 3f+1 \\) nodes for \\( f \\) liars, and more messages (**PBFT**, HotStuff). Blockchains solve the same problem without a fixed list of participants, see the frontiers part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Consensus | Agreement despite failures |
| Quorum | Majority |
| Term, epoch, ballot | Rising number of a leadership |
| Commit index | Up to here it is final |
| Replicated state machine | Same commands, same state |
| Lease | Right for a limited time |
| Leader election | Choosing the leader |
| Linearisable read | Read that asks a majority first |
| BFT | Byzantine fault tolerance |

## Exercises

1. 5 nodes in 2 data centres, 3 + 2. What happens if the one with 3 fails? How do you set it up better?
2. Why are the timeouts random?
3. A client sends a command, the leader commits it and dies before answering. The client repeats it with the new leader. What is needed?

<details><summary>Answers</summary>

1. No majority, standstill. Better 2 + 2 + 1 over three locations.
2. If all started at the same time, all would vote for themselves, again and again.
3. Client and command numbers in the log, so that the state machine recognises repeats. Consensus alone does not give exactly once.

</details>

## Going deeper

- "In Search of an Understandable Consensus Algorithm", Ongaro and Ousterhout. raft.github.io has an animation.
- MIT 6.5840 (formerly 6.824): in the exercises you build Raft and a database on top of it. The best practical course on the subject.
- "Paxos Made Simple", Leslie Lamport.
