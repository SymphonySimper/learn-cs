# Batch processing: from MapReduce on

The data does not fit on one computer, or one computer would take weeks. So a thousand computers work together. How do you program that without having to deal yourself with distribution, failures and stragglers?

## MapReduce

Google, 2004. The programmer writes only two functions. The system does the rest.

- **map**: one record → pairs (key, value).
- **reduce**: a key and *all* its values → result.

In between comes the **shuffle**: everything with the same key moves to the same computer. That is the expensive part.

```rust
use std::collections::BTreeMap;
use std::thread;

type Pairs = Vec<(String, u32)>;

fn map_reduce(inputs: Vec<String>, reducers: usize,
              map: fn(&str) -> Pairs, reduce: fn(&str, &[u32]) -> u32) -> BTreeMap<String, u32> {
    let place = |k: &str| k.bytes().map(usize::from).sum::<usize>() % reducers;
    // map phase: one worker per piece of input, sorting its output into buckets
    let mapped: Vec<Vec<Pairs>> = thread::scope(|s| {
        let workers: Vec<_> = inputs.iter().map(|text| s.spawn(move || {
            let mut buckets = vec![vec![]; reducers];
            for (k, v) in map(text) { buckets[place(&k)].push((k, v)); }
            buckets
        })).collect();
        workers.into_iter().map(|w| w.join().unwrap()).collect()
    });
    // shuffle and reduce: worker r collects bucket r from every mapper
    let mapped = &mapped;
    thread::scope(|s| {
        let workers: Vec<_> = (0..reducers).map(|r| s.spawn(move || {
            let mut groups: BTreeMap<&str, Vec<u32>> = BTreeMap::new();
            for (k, v) in mapped.iter().flat_map(|m| &m[r]) { groups.entry(k).or_default().push(*v); }
            groups.iter().map(|(k, vs)| (k.to_string(), reduce(k, vs))).collect::<Pairs>()
        })).collect();
        workers.into_iter().flat_map(|w| w.join().unwrap()).collect()
    })
}

fn main() {
    let pages = ["the cat and the dog", "the dog barks", "a cat"].map(String::from).to_vec();
    let counts = map_reduce(pages, 2,
        |text| text.split(' ').map(|w| (w.to_string(), 1)).collect(),
        |_, ones| ones.iter().sum());
    println!("{counts:?}");
}
```

```output
{"a": 1, "and": 1, "barks": 1, "cat": 2, "dog": 2, "the": 3}
```

## Why it is so robust

`map` and `reduce` are **pure functions** on unchanging input. If a computer dies, its part is simply done again on another. The result is the same. No transactions, no consensus needed for each step.

**Stragglers**: towards the end, some last tasks always take ten times as long, because of a weak disk or a neighbour. The system starts them a second time elsewhere and takes whichever is ready first (**speculative execution**). It is a cheap trick with a great effect.

**Move the computation to the data**: sending a program of 1 MB is faster than sending 128 MB. In today's fast networks with object storage, it matters less.

## The storage underneath

**GFS** and **HDFS**: files in blocks of 64–128 MB, each three times on different machines and racks. One master knows where everything is. Only large files, only appending.

Three copies cost 200% extra. **Erasure coding** (Reed–Solomon): 10 data blocks + 4 parity blocks. Any 10 of the 14 are enough. 40% extra, and it survives 4 failures. It is Shamir's idea again: a polynomial through points. S3 and others use such codes.

## After MapReduce

Most problems need *chains* of steps. MapReduce writes everything to disk in between. **Spark** keeps intermediate results in memory and plans the entire graph of steps (**DAG**):

- **Lazy**: `filter`, `map` and `join` first only build a plan. Only `count` or `write` starts it. So the optimiser can rearrange.
- **Lineage**: instead of copying results, it remembers *how* they were made. If a part is lost, it is computed anew.
- **Narrow** steps (`filter`, `map`) run on each part for itself. **Wide** ones (`groupBy`, `join`) need a shuffle. When optimising, the number of shuffles is what counts.

Today one rarely writes this by hand, but rather SQL or data frames, and an optimiser does the rest.

## Joins on many machines

- **Broadcast join**: the small table is sent to all. The large table needs no shuffle.
- **Shuffle join**: both are distributed by key.
- **Skew**: one key has 30% of all rows (`country = 'US'`, or `NULL`!). One worker is still busy while 999 wait. The remedy is **salting**: split the key into `US_0` … `US_9`, and copy the other side ten times.

## Graphs

PageRank with MapReduce needs one job per round, which is slow. **Pregel** ("think like a vertex"): each node receives messages, computes, sends to its neighbours, and all in step (**bulk synchronous parallel**).

## Do you need it?

Frank McSherry measured in 2015: many published results from clusters with 100+ cores were slower than *one thread* on a laptop. He called the measure **COST**, "configuration that outperforms a single thread".

A server with 1 TB of memory and 100 cores can be rented by the hour. Polars or DuckDB on it do in minutes what a poorly tuned cluster needs hours for. First count: how large is it really, after compression and with only the needed columns?

## Jargon you can now read

| Term | Meaning |
|---|---|
| Map, shuffle, reduce | Transform; regroup; summarise |
| Combiner | Reducing already at the mapper, saves network |
| Straggler | Straggling task that holds up everything |
| DAG | Graph of steps |
| Lineage | Origin of a partial result |
| Narrow / wide dependency | Without / with shuffle |
| Data skew, salting | Uneven keys; splitting them artificially |
| Erasure coding | Safety with less space than copies |
| BSP | Compute, exchange, wait, repeat |

## Exercises

1. Formulate with map and reduce: the longest word for each initial letter.
2. Compute the *average* per key. Why may the combiner not simply form averages?
3. 1000 tasks run on 100 machines, and each machine fails with 1% probability during the job. How likely is at least one failure?

<details><summary>Answers</summary>

1. map: word → (first letter, word). reduce: the longest one.
2. The average of averages is wrong if the groups are of different size. Pass on (sum, count).
3. 1 − 0.99¹⁰⁰ ≈ 63%. Without automatic repetition, the job would rarely finish.

</details>

## Going deeper

- "MapReduce: Simplified Data Processing on Large Clusters", Dean and Ghemawat.
- "Scalability! But at what COST?", McSherry, Isard and Murray. Four pages, very worth reading.
- *Designing Data-Intensive Applications*, chapter 10.
