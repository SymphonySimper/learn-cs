# System design: case studies

Eight systems you use every day. For each, the *one* difficult point and how it is solved. The solutions are simplified, but the core is right. Try it yourself for ten minutes before you read on. That is where the learning happens.

## 1. A timeline

**Task.** Show the newest posts of everyone I follow.

*When reading* (pull): fetch the newest from each of 500 followed accounts and merge. Writing is cheap then, but reading is expensive.

*When writing* (push, fan-out): put each post into the list of every follower. Reading is one access. But one post by a star with 100 million followers makes 100 million writes.

**Solution**: mixed. Push for normal ones, pull for the few with very many followers, and merge when reading. Lists only for *active* users, only IDs, only the newest 800.

```rust
use std::collections::HashMap;

#[derive(Default)]
struct Feed {
    followers: HashMap<&'static str, Vec<&'static str>>,
    posts: HashMap<&'static str, Vec<(u32, &'static str)>>,
    inbox: HashMap<&'static str, Vec<(u32, &'static str)>>,
    writes: usize,
}
const STAR: usize = 3;

impl Feed {
    fn post(&mut self, who: &'static str, time: u32, text: &'static str) {
        self.posts.entry(who).or_default().push((time, text));
        let fans = self.followers.get(who).cloned().unwrap_or_default();
        if fans.len() >= STAR { return; }                    // readers will fetch it
        for f in fans { self.inbox.entry(f).or_default().push((time, text)); self.writes += 1; }
    }
    fn read(&self, me: &str) -> Vec<&str> {
        let mut all = self.inbox.get(me).cloned().unwrap_or_default();
        for (star, fans) in &self.followers {
            if fans.len() >= STAR && fans.contains(&me) { all.extend(&self.posts[star]); }
        }
        all.sort_by(|a, b| b.cmp(a));
        all.into_iter().map(|p| p.1).collect()
    }
}

fn main() {
    let mut f = Feed::default();
    f.followers.insert("ada", vec!["me", "bob"]);
    f.followers.insert("star", vec!["me", "bob", "cleo", "dan"]);
    f.post("ada", 1, "ada: hello");
    f.post("star", 2, "star: new album");
    f.post("ada", 3, "ada: bye");
    println!("{:?} with {} inbox writes", f.read("me"), f.writes);
}
```

```output
["ada: bye", "star: new album", "ada: hello"] with 4 inbox writes
```

The lesson: **work at writing or at reading** can be chosen, for each case.

## 2. Messenger

**Task.** Messages in order, reliably, also to devices that are offline.

- Each device holds a WebSocket to some server. A table (Redis) knows: device → server.
- Order: a sequence number *per chat*, given by the partition that owns the chat.
- Delivery: store first, then push. The device confirms up to number n. If it comes back: "give me everything after n". So nothing is lost, even if the push gets lost.
- The client gives each message an ID: sending twice does no harm.
- Large groups: store once per *chat*, and not per recipient.
- "Online" status: short-lived, only in memory, only for visible contacts. In large systems this makes more traffic than the messages.

## 3. Video streaming

**Task.** One person uploads a file, and a billion people watch it.

- Uploading: in pieces, resumable, directly to the object store.
- **Transcoding**: cut into segments, convert each into 10 qualities × codecs, in parallel. A graph of jobs.
- Watching: HLS/DASH segments from the CDN. The player chooses the quality.
- The most popular ones lie on servers *within the operators' networks*. Netflix distributes the next day's films there at night.
- Counting views: a stream, approximate at first, exact later.

The lesson: **the difficult part is money**. Bandwidth and storage determine the architecture.

## 4. Taxi service

**Task.** Find the nearest free car. 500,000 cars report their position every 4 s = 125,000/s.

- Positions are worthless after seconds, so keep them *only in memory*.
- **Spatial index**: divide the world into cells (geohash, S2, hexagonal H3). Cell → list of cars. A query looks into its own cell and the neighbours.
- Partition by region, since trips are local.
- Assignment: not "each takes the nearest", but collect requests for a few seconds and solve a matching problem (graph chapter).
- *One car, one trip*: a strongly consistent step, with a lease until the driver accepts.

## 5. Ticket sales

**Task.** 50,000 seats, 2 million people, 10:00 sharp.

- **Waiting room**: a queue in front of everything, at the CDN. It lets in only as many as the shop can stand. That solves 90%.
- A seat goes through these states: `available → held (10 min) → sold`. It changes by a conditional `UPDATE ... WHERE state = 'available'`, in one transaction in *one* database.
- The seat map may be outdated by seconds; the reservation may not.
- Payment with an idempotency key; if it comes after the time limit, refund.

## 6. Payments

**Task.** Never lose money, and never book anything twice.

- **Double-entry bookkeeping**: each movement is two entries whose sum is 0. Entries are *never changed*, only corrected by further ones. The balance is the sum.
- Make everything idempotent.
- State machine: `created → authorised → captured → settled`, with permitted transitions only.
- **Reconciliation** each day: compare your own books with the bank's files. Differences *will* occur. The system must find them.
- Choose consistency before availability.

## 7. Collaborative editor

**Task.** Many type in the same document at the same time.

- All participants of *one* document are connected to *one* server process, which fixes the order (OT, or CRDT with a relay).
- Local changes immediately, others transformed.
- Log of the operations + a snapshot from time to time.
- Cursors: transient, never stored.
- The rest is consistent hashing: document → server.

## 8. Web search

**Task.** Billions of pages, 200 ms.

- Crawler → content store → indexer → inverted index in thousands of parts (partitioned **by document**).
- A query goes to *all* parts; each returns its best 10, which are merged.
- Tail latency is everything: hedged requests, and rather leave out a slow part than wait.
- Several stages: BM25-like for millions, a better model for thousands, an expensive one for a hundred.
- Very common queries: cached.

## What recurs

| Pattern | Where |
|---|---|
| Compute beforehand or on request | 1, 3, 8 |
| Object store for content, database for metadata | 3 |
| One owner per key gives order | 2, 4, 7 |
| Hold with a time limit | 4, 5 |
| Queue against peaks | 3, 5 |
| Only what must be strongly consistent is so | 4, 5, 6 |
| Append instead of changing | 6, 7 |

After a while you see these patterns rather than boxes.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Fan-out on write / on read | Distribute when writing / collect when reading |
| Geospatial index | Search by place |
| Transcoding, ABR ladder | Converting; list of qualities |
| Ledger, reconciliation | Book of entries; comparison |
| Presence | Who is online |
| Virtual waiting room | Queue in front of the shop |
| Hot shard | Overloaded partition |

## Exercises

Design, with the steps of the previous chapter:

1. **Autocomplete** for a search field (answer in 50 ms).
2. A **leaderboard** for a game with 50 million players: top 100, and "you are in place 1,234,567".
3. A **file sync** such as Dropbox.

<details><summary>Hints</summary>

1. For each prefix, the best 10 computed in advance (from the query log, each hour), in memory, in the CDN for short prefixes. Send 50 ms after the last keystroke.
2. Sorted set in Redis: rank in O(log n). Beyond that, an approximation: a histogram of the points is enough for "place around 1.2 million".
3. Files in blocks by content (rolling hash), hash as key: upload only new blocks, deduplicated. Metadata with versions in a strongly consistent database. Notification by long polling. Conflict: keep both copies.

</details>

## Going deeper

- Engineering blogs: Discord ("How Discord Stores Trillions of Messages"), Uber (H3), Figma, Stripe, Netflix.
- "The Google File System", "Bigtable", "Dynamo", "Spanner", "Kafka": five papers from which nearly everything is made.
- highscalability.com, for looking up.
