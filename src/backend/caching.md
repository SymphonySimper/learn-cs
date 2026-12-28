# Caching

"There are only two hard things in computer science: cache invalidation and naming things." (Phil Karlton.) A cache keeps results in order not to have to get or compute them again. You met the idea in the CPU. Here it returns at every level.

## Where there are caches

```text
browser -> CDN -> reverse proxy -> memory of the process -> Redis -> buffer pool -> disk
0 ms      10 ms    ...              0.0001 ms            0.5 ms     in the database
```

The nearer to the user, the greater the gain, and the harder it is to take something back.

## What does it bring?

Mean time = hit rate × fast + (1 − hit rate) × slow. If the cache takes 1 ms and the database 100 ms, you get:

| Hits | Mean | Load on the database |
|---|---|---|
| 90% | 10.9 ms | 10% |
| 99% | 2 ms | 1% |
| 99.9% | 1.1 ms | 0.1% |

From 90% to 99% is ten times less load. And the reverse: if the rate falls from 99% to 90%, the database gets **ten times** as much, suddenly. So a cache does not only make things faster. Often the system cannot survive without it. Know which it is.

Access is mostly unevenly distributed (**Zipf**): a few things are asked for constantly. So a small cache is often enough.

## Patterns

**Cache-aside**, the normal case: look in the cache; if it isn't there, ask the database and put it in. When changing: write to the database, **delete** the cache entry (don't overwrite it).

**Read-through**: the cache does the fetching itself. **Write-through**: write to both, synchronously. **Write-back**: to the cache first, to the database later. Fast, and loses data in a crash. The CPU does it like this.

## Invalidation

When is an entry outdated?

1. **By time** (TTL): entries expire after a while. This is simple and robust. The question is only: how old may it be? 5 seconds are often harmless, and take away nearly all of the load.
2. **On change**: delete the entry when the data change. The cache is then more current, but you must not forget *any* place that changes something. And it is a double write.
3. **By key**: put the version into the key, `user:5:v17`. The old one is never wrong, only unused. For files: a hash in the name.

Always combine 2 with a TTL as a safety net.

A race that surprises many:

```text
A: cache empty, reads old value from the database
B: writes new value to the database, deletes the cache entry
A: puts the old value into the cache        -> stays wrong until the TTL
```

Remedy: short TTL, or store with version numbers ("only if newer").

## The stampede

A popular entry expires. In the same moment 5000 requests find nothing, and all ask the database for the same thing (**thundering herd**, cache stampede).

- **Single flight**: only the first fetches it, and the others wait for its result.
- **Stale-while-revalidate**: go on serving the old one, and renew it in the background.
- **Random TTL**: ±10%, so that not everything expires at once.

```rust
use std::collections::HashMap;
use std::sync::{Arc, Mutex, OnceLock, atomic::{AtomicU32, Ordering}};
use std::{thread, time::Duration};

#[derive(Default)]
struct Cache { cells: Mutex<HashMap<String, Arc<OnceLock<String>>>> }

impl Cache {
    fn get(&self, key: &str, load: impl FnOnce() -> String) -> String {
        let cell = self.cells.lock().unwrap().entry(key.into()).or_default().clone();
        cell.get_or_init(load).clone()          // the first computes, the others wait here
    }
}

fn main() {
    let (cache, queries) = (Cache::default(), AtomicU32::new(0));
    thread::scope(|s| {
        for _ in 0..100 {
            s.spawn(|| cache.get("front page", || {
                queries.fetch_add(1, Ordering::Relaxed);
                thread::sleep(Duration::from_millis(50));      // a slow query
                "content".into()
            }));
        }
    });
    println!("100 requests, {} query", queries.load(Ordering::Relaxed));
}
```

```output
100 requests, 1 query
```

Also remember *non-existence* ("user 999 does not exist"), or else everyone who asks for nonsense gets through to the database (**cache penetration**). For a short time, or with a Bloom filter in front.

## Which entry goes?

When memory is full:

- **LRU**: least recently used. This is a good default. Weakness: one scan over everything flushes out the useful entries.
- **LFU**: least frequently used. Weakness: yesterday's stars remain.
- **W-TinyLFU, S3-FIFO, ARC**: combine both, and admit newcomers only after a trial. They are clearly better in practice.

How to build LRU with hash map and linked list is in the algorithms part.

## Redis

The common shared cache: a hash table in memory with a network connection, one thread, about 100,000 operations per second. It has strings, lists, sets, sorted sets (leaderboards!), counters, expiry times, publish/subscribe and scripts. Valkey is the open fork.

Know what happens when it is full (`maxmemory-policy`), and whether you could stand losing everything in it. If not, it is not a cache but a database, and needs to be treated like one.

**Two levels**: a small cache in the process (nanoseconds, a few seconds of TTL) in front of the shared one. It protects even against hot keys.

## When not

- Before the actual problem has been looked for. A missing index should not be hidden under a cache.
- If each request is different.
- If it must be right at once (rights, account balance at withdrawal).

Every cache adds a new kind of error: "I see something different from you". When debugging, ask first: "Which caches lie in between?"

## Jargon you can now read

| Term | Meaning |
|---|---|
| Hit rate, miss | Share of successes; failure |
| Cache-aside, write-through, write-back | Who writes where and when |
| Invalidation, purge | Making invalid |
| Eviction | Displacement when space is short |
| Stampede, dogpile | Everyone fetches the same at the same time |
| Single flight, request coalescing | Only one fetches |
| Warm / cold cache | Filled; empty |
| Working set | What is used at present |
| Negative caching | Remembering "does not exist" |

## Exercises

1. A database can manage 1000 queries/s. There are 20,000 requests/s. Which hit rate do you need at least?
2. Which TTL for: exchange rates, product description, list of countries, permissions?
3. Why delete rather than overwrite when changing?

<details><summary>Answers</summary>

1. 95%, with no reserve. So rather 98%.
2. Seconds; minutes to hours (delete on change); a day; none, or a few seconds with awareness that a withdrawal takes effect late.
3. With two simultaneous changes, the writes to the cache may arrive in a different order from those to the database, and then the wrong one stays. Deleting is idempotent.

</details>

## Going deeper

- "Caching at Scale With Redis", and Redis' own documentation.
- "Scaling Memcache at Facebook" (paper): all of these problems at large scale.
- "FIFO queues are all you need for cache eviction", Yang et al. (S3-FIFO).
